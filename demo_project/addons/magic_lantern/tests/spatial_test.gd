extends GdUnitTestSuite

const Spatial = preload("res://addons/magic_lantern/spatial.gd")

var _spatial: Node


func before() -> void:
	_spatial = Spatial.new()
	get_tree().root.add_child(_spatial)


func after() -> void:
	_spatial.free()


func test_look_at_returns_deterministic_quaternion_and_euler() -> void:
	var reply: Dictionary = _spatial.handle_spatial_query(
		{"op": "look_at", "from": [0, 0, 0], "target": [0, 0, -1]}
	)
	assert_bool(reply["ok"]).is_true()
	assert_array(reply["result"]["quaternion"]).has_size(4)
	assert_float(reply["result"]["quaternion"][3]).is_equal_approx(1.0, 0.0001)
	assert_array(reply["result"]["euler_degrees"]).has_size(3)


func test_look_at_rejects_coincident_points() -> void:
	var reply: Dictionary = _spatial.handle_spatial_query(
		{"op": "look_at", "from": [0, 0, 0], "target": [0, 0, 0]}
	)
	assert_bool(reply["ok"]).is_false()
	assert_str(reply["error"]).contains("must differ")


func test_transform_point_world_and_node_space() -> void:
	var node: Node3D = auto_free(Node3D.new())
	get_tree().root.add_child(node)
	node.global_position = Vector3(1, 2, 3)
	var reply: Dictionary = (
		_spatial
		. handle_spatial_query(
			{
				"op": "transform_point",
				"point": [4, 6, 3],
				"from_space": "world",
				"to_space": "node",
				"to_node_path": str(node.get_path()),
			}
		)
	)
	assert_bool(reply["ok"]).is_true()
	assert_array(reply["result"]["point"]).is_equal([3.0, 4.0, 0.0])


func test_raycast_hits_real_physics_collider() -> void:
	var body: StaticBody3D = auto_free(StaticBody3D.new())
	var shape := CollisionShape3D.new()
	shape.shape = BoxShape3D.new()
	body.add_child(shape)
	get_tree().root.add_child(body)
	await get_tree().physics_frame
	await get_tree().physics_frame
	var reply: Dictionary = _spatial.handle_spatial_query(
		{"op": "raycast", "from": [0, 0, 2], "to": [0, 0, -2]}
	)
	assert_bool(reply["ok"]).is_true()
	assert_bool(reply["result"]["hit"]).is_true()
	assert_str(reply["result"]["collider_path"]).is_equal(str(body.get_path()))
	assert_float(reply["result"]["distance"]).is_equal_approx(1.5, 0.001)


func test_distance_and_world_bounds_clearance() -> void:
	var a: MeshInstance3D = auto_free(MeshInstance3D.new())
	var b: MeshInstance3D = auto_free(MeshInstance3D.new())
	a.mesh = BoxMesh.new()
	b.mesh = BoxMesh.new()
	get_tree().root.add_child(a)
	get_tree().root.add_child(b)
	b.position = Vector3(3, 0, 0)
	var reply: Dictionary = _spatial.handle_spatial_query(
		{"op": "distance_and_bounds", "a_path": str(a.get_path()), "b_path": str(b.get_path())}
	)
	assert_bool(reply["ok"]).is_true()
	assert_float(reply["result"]["distance"]).is_equal_approx(3.0, 0.0001)
	assert_float(reply["result"]["clearance"]).is_equal_approx(2.0, 0.0001)
	assert_bool(reply["result"]["intersects"]).is_false()


func test_room_entities_returns_play_area_and_existing_anchors() -> void:
	var anchor: XRAnchor3D = auto_free(XRAnchor3D.new())
	get_tree().root.add_child(anchor)
	var reply: Dictionary = _spatial.handle_spatial_query({"op": "room_entities"})
	assert_bool(reply["ok"]).is_true()
	assert_array(reply["result"]["play_area"]).is_empty()
	assert_array(reply["result"]["anchors"]).has_size(1)
	assert_str(reply["result"]["anchors"][0]["node_path"]).is_equal(str(anchor.get_path()))
