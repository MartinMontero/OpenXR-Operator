extends GdUnitTestSuite

const Inject = preload("res://addons/magic_lantern/inject.gd")

var _inject: Node


func before() -> void:
	_inject = Inject.new()
	get_tree().root.add_child(_inject)
	_inject.set_physics_process(false)
	_inject.set_process(false)


func after() -> void:
	_inject.release_control("all")
	_inject.free()


func test_set_pose_fabricates_controller_tracker_without_scene_node() -> void:
	var reply: Dictionary = _inject.handle_inject(
		{"op": "set_pose", "target": "left", "target_position": [1, 2, 3]}
	)
	assert_bool(reply["ok"]).is_true()
	var tracker := XRServer.get_tracker(&"left_hand") as XRControllerTracker
	assert_object(tracker).is_not_null()
	assert_vector(tracker.get_pose(&"default").transform.origin).is_equal(Vector3(1, 2, 3))
	assert_int(tracker.get_pose(&"default").tracking_confidence).is_equal(
		XRPose.XR_TRACKING_CONFIDENCE_HIGH
	)


func test_head_pose_and_gaze_use_active_xr_camera() -> void:
	var origin: XROrigin3D = auto_free(XROrigin3D.new())
	var camera := XRCamera3D.new()
	origin.add_child(camera)
	get_tree().root.add_child(origin)
	var reply: Dictionary = _inject.handle_inject(
		{"op": "set_pose", "target": "head", "target_position": [1, 2, 3]}
	)
	assert_bool(reply["ok"]).is_true()
	assert_vector(camera.global_position).is_equal(Vector3(1, 2, 3))
	var gaze: Dictionary = _inject.handle_inject({"op": "set_gaze", "target_world_pos": [1, 2, 2]})
	assert_bool(gaze["ok"]).is_true()
	var tracker := XRServer.get_tracker(&"agent/eyes") as XRPositionalTracker
	assert_object(tracker).is_not_null()
	assert_bool(tracker.has_pose(&"gaze")).is_true()


func test_move_smooth_interpolates_and_supplies_velocity() -> void:
	var controller: XRController3D = auto_free(XRController3D.new())
	controller.tracker = &"left_hand"
	get_tree().root.add_child(controller)
	var reply: Dictionary = _inject.handle_inject(
		{"op": "move_smooth", "target": "left", "target_position": [1, 0, 0], "duration_ms": 32}
	)
	assert_bool(reply["ok"]).is_true()
	_inject._physics_process(0.016)
	var tracker := XRServer.get_tracker(&"left_hand") as XRControllerTracker
	assert_vector(tracker.get_pose(&"default").linear_velocity).is_not_equal(Vector3.ZERO)
	_inject._physics_process(0.016)
	assert_vector(controller.global_position).is_equal_approx(
		Vector3.ONE * Vector3(1, 0, 0), Vector3.ONE * 0.0001
	)


func test_vector2_and_pulse_use_tracker_inputs() -> void:
	var reply: Dictionary = _inject.handle_inject(
		{"op": "input_vector2", "hand": "right", "action": "thumbstick", "x": 0.25, "y": -0.5}
	)
	assert_bool(reply["ok"]).is_true()
	var tracker := XRServer.get_tracker(&"right_hand") as XRControllerTracker
	assert_vector(tracker.get_input(&"thumbstick")).is_equal(Vector2(0.25, -0.5))
	var pulse: Dictionary = _inject.handle_inject(
		{"op": "pulse_button", "hand": "right", "action": "primary", "hold_ms": 16}
	)
	assert_bool(pulse["ok"]).is_true()
	assert_bool(tracker.get_input(&"primary")).is_true()
	_inject._physics_process(0.017)
	assert_bool(tracker.get_input(&"primary")).is_false()


func test_hand_gestures_joints_and_readback() -> void:
	var open: Dictionary = _inject.handle_inject(
		{"op": "hand_gesture", "hand": "left", "gesture": "open"}
	)
	assert_bool(open["ok"]).is_true()
	var open_read: Dictionary = _inject.handle_inject({"op": "read_hands", "hand": "left"})
	var open_distance: float = open_read["hands"]["left"]["pinch_distance"]
	var pinch: Dictionary = _inject.handle_inject(
		{"op": "hand_gesture", "hand": "left", "gesture": "pinch", "strength": 1.0}
	)
	assert_bool(pinch["ok"]).is_true()
	var read: Dictionary = _inject.handle_inject({"op": "read_hands", "hand": "left"})
	assert_float(read["hands"]["left"]["pinch_distance"]).is_less(open_distance)
	assert_int(read["hands"]["left"]["joints"].size()).is_equal(XRHandTracker.HAND_JOINT_MAX)
	var override: Dictionary = _inject.handle_inject(
		{
			"op": "set_hand_joints",
			"hand": "left",
			"joints": {"thumb_tip": {"position": [0.1, 0.2, 0.3]}}
		}
	)
	assert_bool(override["ok"]).is_true()
	var tracker := XRServer.get_tracker(&"/user/hand_tracker/left") as XRHandTracker
	(
		assert_vector(tracker.get_hand_joint_transform(XRHandTracker.HAND_JOINT_THUMB_TIP).origin)
		. is_equal(Vector3(0.1, 0.2, 0.3))
	)


func test_rebound_agent_controller_name_remains_discoverable() -> void:
	var controller: XRController3D = auto_free(XRController3D.new())
	controller.tracker = &"agent/left_hand"
	get_tree().root.add_child(controller)
	assert_object(_inject._find_controller(&"left_hand")).is_equal(controller)


func test_release_control_removes_owned_synthetic_trackers() -> void:
	_inject.handle_inject({"op": "set_gaze", "target_world_pos": [0, 0, -1]})
	assert_object(XRServer.get_tracker(&"agent/eyes")).is_not_null()
	var reply: Dictionary = _inject.handle_inject({"op": "release_control"})
	assert_bool(reply["ok"]).is_true()
	assert_object(XRServer.get_tracker(&"agent/eyes")).is_null()
