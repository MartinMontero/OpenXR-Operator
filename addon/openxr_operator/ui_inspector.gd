## Interactive Control discovery, including SubViewport-to-3D panel projection.
extends Node

const _INTERACTIVE_CLASSES := [
	"BaseButton", "Range", "LineEdit", "TextEdit", "ItemList", "OptionButton"
]


func register_on(server: Node) -> void:
	server.register_command("ui_elements", handle_ui_elements)


func handle_ui_elements(_msg: Dictionary) -> Dictionary:
	var elements: Array = []
	var seen := {}
	for node in _all_controls():
		if not _is_interactive(node) or seen.has(str(node.get_path())):
			continue
		seen[str(node.get_path())] = true
		var element := _serialize_control(node)
		var viewport := _owning_subviewport(node)
		if viewport != null:
			var panel := _find_panel_for_viewport(viewport)
			if panel != null:
				_project_to_panel(element, node, viewport, panel)
		elements.append(element)
	return {"ok": true, "elements": elements, "count": elements.size()}


func _all_controls() -> Array[Control]:
	var controls: Array[Control] = []
	_collect_controls(get_tree().root, controls)
	return controls


func _collect_controls(node: Node, out: Array[Control]) -> void:
	if node is Control:
		out.append(node)
	for child in node.get_children():
		_collect_controls(child, out)


func _is_interactive(node: Node) -> bool:
	for interactive_class in _INTERACTIVE_CLASSES:
		if node.is_class(interactive_class):
			return true
	return false


func _owning_subviewport(control: Control) -> SubViewport:
	var node := control.get_parent()
	while node != null:
		if node is SubViewport:
			return node
		node = node.get_parent()
	return null


func _serialize_control(control: Control) -> Dictionary:
	var rect := control.get_global_rect()
	var viewport := control.get_viewport()
	var viewport_size := Vector2(viewport.size)
	if viewport_size.x <= 0.0 or viewport_size.y <= 0.0:
		viewport_size = viewport.get_visible_rect().size
	var uv := rect.get_center()
	if viewport_size.x > 0.0 and viewport_size.y > 0.0:
		uv /= viewport_size
	return {
		"node_path": str(control.get_path()),
		"control_class": control.get_class(),
		"label_text": _label_text(control),
		"state": _control_state(control),
		"viewport_2d_rect":
		{
			"position": [rect.position.x, rect.position.y],
			"size": [rect.size.x, rect.size.y],
		},
		"uv": [uv.x, uv.y],
	}


func _control_state(control: Control) -> Dictionary:
	var state := {"visible": control.is_visible_in_tree()}
	if control is BaseButton:
		state["disabled"] = control.disabled
		state["button_pressed"] = control.button_pressed
	if control is Range:
		state["value"] = control.value
		state["min_value"] = control.min_value
		state["max_value"] = control.max_value
	if control is LineEdit:
		state["editable"] = control.editable
	if control is TextEdit:
		state["editable"] = control.editable
	if control is ItemList:
		state["selected_items"] = Array(control.get_selected_items()).map(func(i): return int(i))
	return state


func _label_text(control: Control) -> String:
	if control is OptionButton and control.selected >= 0:
		return control.get_item_text(control.selected)
	for property_name in ["text", "placeholder_text"]:
		for info in control.get_property_list():
			if info.get("name") == property_name:
				return str(control.get(property_name))
	if control is ItemList and control.item_count > 0:
		var labels: Array = []
		for index in control.item_count:
			labels.append(control.get_item_text(index))
		return ", ".join(labels)
	return ""


func _find_panel_for_viewport(viewport: SubViewport) -> MeshInstance3D:
	for candidate in get_tree().root.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := candidate as MeshInstance3D
		if mesh_instance == null:
			continue
		if not (mesh_instance.mesh is QuadMesh or mesh_instance.mesh is PlaneMesh):
			continue
		var material := mesh_instance.get_active_material(0) as StandardMaterial3D
		if material == null or not material.albedo_texture is ViewportTexture:
			continue
		if material.albedo_texture == viewport.get_texture():
			return mesh_instance
	return null


func _project_to_panel(
	element: Dictionary, control: Control, viewport: SubViewport, panel: MeshInstance3D
) -> void:
	var viewport_size := Vector2(viewport.size)
	if viewport_size.x <= 0.0 or viewport_size.y <= 0.0:
		return
	var uv := control.get_global_rect().get_center() / viewport_size
	var quad_size := Vector2.ONE
	if panel.mesh is QuadMesh:
		quad_size = panel.mesh.size
	elif panel.mesh is PlaneMesh:
		quad_size = panel.mesh.size
	var local_pos := Vector3((uv.x - 0.5) * quad_size.x, (0.5 - uv.y) * quad_size.y, 0.0)
	element["uv"] = [uv.x, uv.y]
	element["world_position"] = _vec_array(panel.to_global(local_pos))
	element["world_normal"] = _vec_array(panel.global_transform.basis.z.normalized())
	element["panel_path"] = str(panel.get_path())
	element["subviewport_path"] = str(viewport.get_path())


func _vec_array(value: Vector3) -> Array:
	return [value.x, value.y, value.z]
