## Deterministic, read-only spatial math and engine queries for wire protocol v4.
extends Node


func register_on(server: Node) -> void:
	server.register_command("spatial_query", handle_spatial_query)


func handle_spatial_query(msg: Dictionary) -> Dictionary:
	var op := str(msg.get("op", msg.get("query", "")))
	var result: Dictionary
	match op:
		"look_at":
			result = _look_at(msg)
		"raycast":
			result = _raycast(msg)
		"transform_point":
			result = _transform_point(msg)
		"distance_and_bounds":
			result = _distance_and_bounds(msg)
		"room_entities":
			result = _room_entities()
		_:
			return _error("unknown spatial_query op '%s'" % op)
	if result.has("error"):
		return {"ok": false, "error": result["error"]}
	return {"ok": true, "op": op, "result": result}


func _look_at(msg: Dictionary) -> Dictionary:
	if not _is_vec3(msg.get("from")) or not _is_vec3(msg.get("target")):
		return {"error": "look_at requires from and target as [x,y,z]"}
	var from_v := _vec3(msg["from"])
	var target_v := _vec3(msg["target"])
	var up_v := Vector3.UP
	if msg.has("up"):
		if not _is_vec3(msg["up"]):
			return {"error": "up must be [x,y,z]"}
		up_v = _vec3(msg["up"])
	if from_v.is_equal_approx(target_v):
		return {"error": "look_at from and target must differ"}
	if up_v.length_squared() < 0.000001:
		return {"error": "look_at up vector must be non-zero"}
	var transform := Transform3D(Basis.IDENTITY, from_v).looking_at(target_v, up_v)
	var quaternion := transform.basis.get_rotation_quaternion()
	var euler := transform.basis.get_euler()
	return {
		"quaternion": _quat_array(quaternion),
		"euler_degrees": _vec_array(euler * (180.0 / PI)),
	}


func _raycast(msg: Dictionary) -> Dictionary:
	if not _is_vec3(msg.get("from")) or not _is_vec3(msg.get("to")):
		return {"error": "raycast requires from and to as [x,y,z]"}
	var from_v := _vec3(msg["from"])
	var to_v := _vec3(msg["to"])
	var world := get_tree().root.world_3d
	if world == null:
		return {"error": "raycast requires a World3D"}
	var mask := int(msg.get("collision_mask", 0xFFFFFFFF))
	var query := PhysicsRayQueryParameters3D.create(from_v, to_v, mask)
	var hit := world.direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return {"hit": false, "distance": from_v.distance_to(to_v)}
	var position: Vector3 = hit.get("position", Vector3.ZERO)
	var normal: Vector3 = hit.get("normal", Vector3.ZERO)
	var collider_path := ""
	var collider: Variant = hit.get("collider")
	if collider is Node:
		collider_path = str(collider.get_path())
	return {
		"hit": true,
		"collider_path": collider_path,
		"position": _vec_array(position),
		"normal": _vec_array(normal),
		"distance": from_v.distance_to(position),
	}


func _transform_point(msg: Dictionary) -> Dictionary:
	if not _is_vec3(msg.get("point")):
		return {"error": "transform_point requires point as [x,y,z]"}
	var from_space := str(msg.get("from_space", "world"))
	var to_space := str(msg.get("to_space", "world"))
	var from_node := _space_node(
		from_space, str(msg.get("from_node_path", msg.get("from_node", "")))
	)
	var to_node := _space_node(to_space, str(msg.get("to_node_path", msg.get("to_node", ""))))
	if from_node == null and from_space != "world":
		return {"error": "unknown from_space or node: %s" % from_space}
	if to_node == null and to_space != "world":
		return {"error": "unknown to_space or node: %s" % to_space}
	var world_point := _vec3(msg["point"])
	if from_node != null:
		world_point = from_node.to_global(world_point)
	var local_point := world_point
	if to_node != null:
		local_point = to_node.to_local(world_point)
	return {"point": _vec_array(local_point), "world_point": _vec_array(world_point)}


func _space_node(space: String, node_path: String) -> Node3D:
	if space == "world":
		return null
	if space == "head":
		var camera := _active_camera()
		if camera != null:
			return camera
		for origin in get_tree().root.find_children("*", "XROrigin3D", true, false):
			return origin as XROrigin3D
		return null
	var path := node_path
	if path.is_empty() and space.begins_with("/"):
		path = space
	var node := get_node_or_null(NodePath(path))
	return node as Node3D


func _active_camera() -> Camera3D:
	var root_vp := get_tree().root.get_viewport()
	var camera := root_vp.get_camera_3d()
	if camera != null:
		return camera
	for candidate in get_tree().root.find_children("*", "XRCamera3D", true, false):
		return candidate as XRCamera3D
	return null


func _distance_and_bounds(msg: Dictionary) -> Dictionary:
	var a_path := str(msg.get("a_path", msg.get("a", "")))
	var b_path := str(msg.get("b_path", msg.get("b", "")))
	var a := get_node_or_null(NodePath(a_path)) as Node3D
	var b := get_node_or_null(NodePath(b_path)) as Node3D
	if a == null or b == null:
		return {"error": "distance_and_bounds requires two Node3D paths (a_path, b_path)"}
	var aabb_a := _world_aabb(a)
	var aabb_b := _world_aabb(b)
	var gap := Vector3.ZERO
	for axis in 3:
		var axis_gap: float = maxf(
			aabb_a.position[axis] - aabb_b.end[axis], aabb_b.position[axis] - aabb_a.end[axis]
		)
		gap[axis] = maxf(0.0, axis_gap)
	return {
		"distance": a.global_position.distance_to(b.global_position),
		"clearance": gap.length(),
		"delta": _vec_array(b.global_position - a.global_position),
		"aabb_a": _aabb_dict(aabb_a),
		"aabb_b": _aabb_dict(aabb_b),
		"intersects": aabb_a.intersects(aabb_b),
		"a_contains_b": aabb_a.encloses(aabb_b),
		"b_contains_a": aabb_b.encloses(aabb_a),
	}


func _room_entities() -> Dictionary:
	var boundary: Array = []
	var xr := XRServer.primary_interface
	if xr != null and xr.is_initialized():
		for point in xr.get_play_area():
			boundary.append(_vec_array(point))
	var anchors: Array = []
	for node in get_tree().root.find_children("*", "XRAnchor3D", true, false):
		anchors.append(_anchor_dict(node))
	# Optional vendor scene managers are discovered reflectively only. No
	# vendor script, class dependency, SDK, or binary is imported here.
	if ClassDB.class_exists(&"OpenXRFbSceneManager"):
		for node in get_tree().root.find_children("*", "OpenXRFbSceneManager", true, false):
			anchors.append(_anchor_dict(node))
	return {"play_area": boundary, "anchors": anchors}


func _anchor_dict(node: Node) -> Dictionary:
	var out := {"node_path": str(node.get_path()), "class": node.get_class()}
	if node is Node3D:
		out["global_position"] = _vec_array(node.global_position)
		out["quaternion"] = _quat_array(node.global_transform.basis.get_rotation_quaternion())
		out["bounds"] = _aabb_dict(_world_aabb(node))
	for property_name in ["label", "semantic_label"]:
		if _has_property(node, property_name):
			out["label"] = str(node.get(property_name))
	return out


func _world_aabb(node: Node3D) -> AABB:
	if node is VisualInstance3D:
		return node.global_transform * node.get_aabb()
	return AABB(node.global_position, Vector3.ZERO)


func _has_property(node: Object, property_name: String) -> bool:
	for info in node.get_property_list():
		if info.get("name") == property_name:
			return true
	return false


func _is_vec3(value: Variant) -> bool:
	if value is Vector3:
		return true
	if not value is Array or value.size() != 3:
		return false
	for component in value:
		if not (component is int or component is float):
			return false
	return true


func _vec3(value: Variant) -> Vector3:
	if value is Vector3:
		return value
	return Vector3(float(value[0]), float(value[1]), float(value[2]))


func _vec_array(value: Vector3) -> Array:
	return [value.x, value.y, value.z]


func _quat_array(value: Quaternion) -> Array:
	return [value.x, value.y, value.z, value.w]


func _aabb_dict(value: AABB) -> Dictionary:
	return {"position": _vec_array(value.position), "size": _vec_array(value.size)}


func _error(message: String) -> Dictionary:
	return {"ok": false, "error": message}
