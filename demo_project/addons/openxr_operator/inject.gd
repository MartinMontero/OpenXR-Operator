## Native XRServer tracker fabrication and desktop-harness injection (v4).
extends Node

const _ALLOWED_TRACKERS: Array[String] = ["left_hand", "right_hand"]
const _HAND_TO_TRACKER := {"left": "left_hand", "right": "right_hand"}
const _DEFAULT_POSITION := Vector3.ZERO
const _DEFAULT_ROTATION := Quaternion.IDENTITY
const _POSE_NAMES: Array[StringName] = [&"default", &"aim", &"grip", &"palm"]
const _JOINT_FLAGS := (
	XRHandTracker.HAND_JOINT_FLAG_ORIENTATION_VALID
	| XRHandTracker.HAND_JOINT_FLAG_ORIENTATION_TRACKED
	| XRHandTracker.HAND_JOINT_FLAG_POSITION_VALID
	| XRHandTracker.HAND_JOINT_FLAG_POSITION_TRACKED
)

var _owned_trackers: Dictionary = {}
var _original_controller_trackers: Dictionary = {}
var _original_hand_trackers: Dictionary = {}
var _original_hand_node_trackers: Dictionary = {}
var _motions: Dictionary = {}
var _pulses: Array[Dictionary] = []
var _head_override := Transform3D.IDENTITY
var _head_override_active := false
var _head_node_path := NodePath("")


func _ready() -> void:
	process_priority = 1000
	set_process(true)
	set_physics_process(true)


func register_on(server: Node) -> void:
	server.register_command("inject", handle_inject)


# Command dispatch keeps each operation explicit and auditable.
# gdlint: disable=max-returns
func handle_inject(msg: Dictionary) -> Dictionary:
	var op := str(msg.get("op", ""))
	match op:
		"move_controller", "press":
			var tracker := _resolve_tracker(msg)
			if tracker.is_empty():
				var given := str(msg.get("tracker", msg.get("hand", "")))
				return _failure(
					(
						"tracker rejected: must be one of %s, got '%s'"
						% ["/".join(_ALLOWED_TRACKERS), given]
					)
				)
			return (
				_move_controller(msg, tracker) if op == "move_controller" else _press(msg, tracker)
			)
		"set_pose":
			return _set_pose(msg)
		"move_smooth":
			return _move_smooth(msg)
		"input_vector2":
			return _input_vector2(msg)
		"pulse_button":
			return _pulse_button(msg)
		"hand_gesture":
			return _hand_gesture(msg)
		"set_hand_joints":
			return _set_hand_joints(msg)
		"read_hands":
			return _read_hands(msg)
		"set_gaze":
			return _set_gaze(msg)
		"release_control":
			return release_control(str(msg.get("target", "all")))
		_:
			return _failure("unknown inject op '%s'" % op)


func _resolve_tracker(msg: Dictionary) -> String:
	if msg.has("tracker"):
		var tracker := str(msg.get("tracker"))
		return tracker if _ALLOWED_TRACKERS.has(tracker) else ""
	return _HAND_TO_TRACKER.get(str(msg.get("hand", "")), "")


func _find_controller(tracker: StringName) -> XRController3D:
	var hand := "left" if tracker == &"left_hand" else "right"
	for node in get_tree().root.find_children("*", "XRController3D", true, false):
		var controller := node as XRController3D
		if (
			controller != null
			and (
				controller.tracker == tracker
				or controller.tracker == StringName("agent/%s_hand" % hand)
			)
		):
			return controller
	return null


func _move_controller(msg: Dictionary, tracker: String) -> Dictionary:
	var controller := _find_controller(tracker)
	if controller == null:
		return _bind_failure(tracker)
	var position := _to_vector3(msg.get("position"), _DEFAULT_POSITION)
	var rotation := _to_quaternion(msg.get("rotation"), _DEFAULT_ROTATION)
	controller.transform = Transform3D(Basis(rotation), position)
	var actual := controller.transform
	if (
		not actual.origin.is_equal_approx(position)
		or not actual.basis.get_rotation_quaternion().is_equal_approx(rotation)
	):
		return _failure("binding assertion failed: pose did not land on %s" % controller.get_path())
	var hand := _hand_for_tracker(tracker)
	var xr_tracker := _ensure_controller_tracker(hand)
	_apply_tracker_pose(xr_tracker, controller.transform, Vector3.ZERO, Vector3.ZERO)
	return {"ok": true, "tier": "a3", "tracker": tracker, "node": str(controller.get_path())}


func _press(msg: Dictionary, tracker: String) -> Dictionary:
	var controller := _find_controller(tracker)
	if controller == null:
		return _bind_failure(tracker)
	var action := str(msg.get("action_name", msg.get("action", "")))
	if action.is_empty():
		return _failure("press rejected: empty action_name")
	var value := float(msg.get("float_value", msg.get("value", 1.0)))
	if not InputMap.has_action(action):
		InputMap.add_action(action)
	if value > 0.0:
		Input.action_press(action, value)
	else:
		Input.action_release(action)
	var pressed := Input.is_action_pressed(action)
	if value > 0.0 and not pressed:
		return _failure("binding assertion failed: Input action '%s' not pressed" % action)
	if value <= 0.0 and pressed:
		return _failure("binding assertion failed: Input action '%s' still pressed" % action)
	var hand := _hand_for_tracker(tracker)
	var xr_tracker := _ensure_controller_tracker(hand)
	var input_value: Variant = value
	if str(msg.get("input_type", "")) != "float" and (value == 0.0 or value == 1.0):
		input_value = value > 0.0
	xr_tracker.set_input(StringName(action), input_value)
	return {"ok": true, "tier": "a3", "tracker": tracker, "action": action}


func _runtime_active() -> bool:
	var xr := XRServer.primary_interface
	return xr != null and xr.is_initialized()


func _ensure_controller_tracker(hand: String) -> XRControllerTracker:
	var name := "agent/%s_hand" % hand if _runtime_active() else "%s_hand" % hand
	var existing := XRServer.get_tracker(StringName(name))
	if existing is XRControllerTracker:
		return existing
	var tracker := XRControllerTracker.new()
	tracker.name = StringName(name)
	tracker.description = "Magic Lantern synthetic %s controller" % hand
	XRServer.add_tracker(tracker)
	_owned_trackers[name] = tracker
	if _runtime_active():
		_rebind_controllers(hand, StringName(name))
	return tracker


func _rebind_controllers(hand: String, tracker_name: StringName) -> void:
	var original := StringName(_HAND_TO_TRACKER[hand])
	for node in get_tree().root.find_children("*", "XRController3D", true, false):
		var controller := node as XRController3D
		if controller == null:
			continue
		if controller.tracker == original or controller.tracker == tracker_name:
			var id := controller.get_instance_id()
			if not _original_controller_trackers.has(id):
				_original_controller_trackers[id] = [controller, controller.tracker]
			controller.tracker = tracker_name


func _set_pose(msg: Dictionary) -> Dictionary:
	var target := str(msg.get("target", msg.get("hand", "")))
	if not ["head", "left", "right"].has(target):
		return _failure("set_pose target must be head, left, or right")
	if not _is_vec3(msg.get("target_position", msg.get("position"))):
		return _failure("set_pose requires target_position [x,y,z]")
	var transform := Transform3D.IDENTITY
	transform.origin = _to_vector3(msg.get("target_position", msg.get("position")), Vector3.ZERO)
	var rotation_value: Variant = msg.get("target_quaternion", msg.get("rotation"))
	if rotation_value != null:
		if not _is_quat(rotation_value):
			return _failure("target_quaternion must be [x,y,z,w]")
		transform.basis = Basis(_to_quaternion(rotation_value, Quaternion.IDENTITY).normalized())
	else:
		transform.basis = _current_basis(target)
	_apply_pose(target, transform, Vector3.ZERO, Vector3.ZERO)
	return {
		"ok": true,
		"target": target,
		"position": _vec_array(transform.origin),
		"quaternion": _quat_array(transform.basis.get_rotation_quaternion())
	}


func _move_smooth(msg: Dictionary) -> Dictionary:
	var target := str(msg.get("target", msg.get("hand", "")))
	if not ["head", "left", "right"].has(target):
		return _failure("move_smooth target must be head, left, or right")
	if not _is_vec3(msg.get("target_position", msg.get("position"))):
		return _failure("move_smooth requires target_position [x,y,z]")
	var duration_ms := clampi(int(msg.get("duration_ms", 250)), 16, 10000)
	var start := _current_transform(target)
	var destination := _to_vector3(msg.get("target_position", msg.get("position")), start.origin)
	var rotation := start.basis.get_rotation_quaternion()
	var rotation_value: Variant = msg.get("target_quaternion", msg.get("rotation"))
	if rotation_value != null:
		if not _is_quat(rotation_value):
			return _failure("target_quaternion must be [x,y,z,w]")
		rotation = _to_quaternion(rotation_value, rotation).normalized()
	_motions[target] = {
		"from": start.origin,
		"to": destination,
		"from_rotation": start.basis.get_rotation_quaternion(),
		"to_rotation": rotation,
		"previous": start.origin,
		"elapsed": 0.0,
		"duration": float(duration_ms) / 1000.0,
	}
	return {"ok": true, "target": target, "duration_ms": duration_ms, "pending": true}


func _physics_process(delta: float) -> void:
	if delta <= 0.0:
		return
	for target in _motions.keys():
		var motion: Dictionary = _motions[target]
		motion["elapsed"] = minf(float(motion["elapsed"]) + delta, float(motion["duration"]))
		var t := float(motion["elapsed"]) / float(motion["duration"])
		var eased := t * t * (3.0 - 2.0 * t)
		var next_position: Vector3 = motion["from"].lerp(motion["to"], eased)
		var rotation: Quaternion = motion["from_rotation"].slerp(motion["to_rotation"], eased)
		var linear: Vector3 = (next_position - Vector3(motion["previous"])) / delta
		_apply_pose(str(target), Transform3D(Basis(rotation), next_position), linear, Vector3.ZERO)
		motion["previous"] = next_position
		if t >= 1.0:
			_motions.erase(target)
	for index in range(_pulses.size() - 1, -1, -1):
		var pulse := _pulses[index]
		pulse["remaining"] = float(pulse["remaining"]) - delta
		if float(pulse["remaining"]) <= 0.0:
			_set_controller_input(pulse["hand"], pulse["action"], false)
			_pulses.remove_at(index)


func _process(_delta: float) -> void:
	if _head_override_active:
		var head := get_node_or_null(_head_node_path) as Node3D
		if head != null:
			head.global_transform = _head_override


func _apply_pose(target: String, transform: Transform3D, linear: Vector3, angular: Vector3) -> void:
	if target == "head":
		_apply_head_pose(transform, linear, angular)
		return
	var tracker := _ensure_controller_tracker(target)
	_apply_tracker_pose(tracker, transform, linear, angular)
	if not _runtime_active():
		var controller := _find_controller(StringName(_HAND_TO_TRACKER[target]))
		if controller != null:
			controller.global_transform = transform


func _apply_head_pose(transform: Transform3D, linear: Vector3, angular: Vector3) -> void:
	var head := _find_head()
	if head != null:
		_head_override = transform
		_head_node_path = head.get_path()
		_head_override_active = true
		head.global_transform = transform
	var tracker := XRServer.get_tracker(&"agent/head")
	if not tracker is XRPositionalTracker:
		tracker = XRPositionalTracker.new()
		tracker.name = &"agent/head"
		tracker.description = "Magic Lantern synthetic head"
		XRServer.add_tracker(tracker)
		_owned_trackers["agent/head"] = tracker
	_apply_tracker_pose(tracker, transform, linear, angular)


func _find_head() -> Node3D:
	var camera := get_tree().root.get_viewport().get_camera_3d()
	if camera != null:
		return camera
	for candidate in get_tree().root.find_children("*", "XRCamera3D", true, false):
		return candidate as XRCamera3D
	for candidate in get_tree().root.find_children("*", "XROrigin3D", true, false):
		return candidate as XROrigin3D
	return null


func _current_transform(target: String) -> Transform3D:
	if target == "head":
		var head := _find_head()
		return head.global_transform if head != null else Transform3D.IDENTITY
	var controller := _find_controller(StringName(_HAND_TO_TRACKER[target]))
	if controller != null:
		return controller.global_transform
	var tracker := _ensure_controller_tracker(target)
	if tracker.has_pose(&"default"):
		return tracker.get_pose(&"default").transform
	return Transform3D.IDENTITY


func _current_basis(target: String) -> Basis:
	return _current_transform(target).basis


func _apply_tracker_pose(
	tracker: XRPositionalTracker, transform: Transform3D, linear: Vector3, angular: Vector3
) -> void:
	for pose_name in _POSE_NAMES:
		tracker.set_pose(pose_name, transform, linear, angular, XRPose.XR_TRACKING_CONFIDENCE_HIGH)


func _input_vector2(msg: Dictionary) -> Dictionary:
	var hand := str(msg.get("hand", ""))
	if not ["left", "right"].has(hand):
		return _failure("input_vector2 hand must be left or right")
	var action := str(msg.get("action", msg.get("action_name", "")))
	if action.is_empty():
		return _failure("input_vector2 requires an action")
	var x := float(msg.get("x", 0.0))
	var y := float(msg.get("y", 0.0))
	if x < -1.0 or x > 1.0 or y < -1.0 or y > 1.0:
		return _failure("input_vector2 x and y must be within -1..1")
	var tracker := _ensure_controller_tracker(hand)
	tracker.set_input(StringName(action), Vector2(x, y))
	return {"ok": true, "hand": hand, "action": action, "value": [x, y]}


func _pulse_button(msg: Dictionary) -> Dictionary:
	var hand := str(msg.get("hand", ""))
	if not ["left", "right"].has(hand):
		return _failure("pulse_button hand must be left or right")
	var action := str(msg.get("action", msg.get("action_name", "")))
	if action.is_empty():
		return _failure("pulse_button requires an action")
	var hold_ms := clampi(int(msg.get("hold_ms", 100)), 16, 5000)
	_set_controller_input(hand, action, true)
	_pulses.append({"hand": hand, "action": action, "remaining": float(hold_ms) / 1000.0})
	return {"ok": true, "hand": hand, "action": action, "hold_ms": hold_ms, "pending": true}


func _set_controller_input(hand: String, action: String, value: Variant) -> void:
	var tracker := _ensure_controller_tracker(hand)
	tracker.set_input(StringName(action), value)
	if InputMap.has_action(action):
		if (value is bool and value) or (value is float and value > 0.0):
			Input.action_press(action, float(value))
		elif value is bool or value is float:
			Input.action_release(action)


func _set_gaze(msg: Dictionary) -> Dictionary:
	var target_value: Variant = msg.get(
		"target_world_pos", msg.get("target_position", msg.get("target"))
	)
	if not _is_vec3(target_value):
		return _failure("set_gaze requires target_world_pos [x,y,z]")
	var target := _to_vector3(target_value, Vector3.ZERO)
	var head := _find_head()
	var origin := head.global_position if head != null else Vector3.ZERO
	if _is_vec3(msg.get("origin")):
		origin = _to_vector3(msg["origin"], origin)
	if origin.is_equal_approx(target):
		return _failure("set_gaze origin and target must differ")
	var transform := Transform3D(Basis.IDENTITY, origin).looking_at(target, Vector3.UP)
	var tracker := XRServer.get_tracker(&"agent/eyes")
	if not tracker is XRPositionalTracker:
		tracker = XRPositionalTracker.new()
		tracker.name = &"agent/eyes"
		tracker.profile = &"/user/eyes_ext"
		tracker.description = "Magic Lantern synthetic eye gaze"
		XRServer.add_tracker(tracker)
		_owned_trackers["agent/eyes"] = tracker
	tracker.set_pose(
		&"default", transform, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH
	)
	tracker.set_pose(
		&"gaze", transform, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH
	)
	return {
		"ok": true,
		"position": _vec_array(origin),
		"quaternion": _quat_array(transform.basis.get_rotation_quaternion())
	}


func _ensure_hand_tracker(hand: String) -> XRHandTracker:
	var name := (
		"agent/hand_%s_joints" % hand if _runtime_active() else "/user/hand_tracker/%s" % hand
	)
	var existing := XRServer.get_tracker(StringName(name))
	if existing is XRHandTracker:
		return existing
	var tracker := XRHandTracker.new()
	tracker.name = StringName(name)
	tracker.description = "Magic Lantern synthetic %s hand" % hand
	tracker.hand_tracking_source = XRHandTracker.HAND_TRACKING_SOURCE_UNOBSTRUCTED
	tracker.has_tracking_data = true
	XRServer.add_tracker(tracker)
	_owned_trackers[name] = tracker
	if _runtime_active():
		for node in get_tree().root.find_children("*", "XRHandModifier3D", true, false):
			var modifier := node as XRHandModifier3D
			var bound := str(modifier.hand_tracker).to_lower()
			if hand in bound or hand in str(modifier.name).to_lower():
				var id := modifier.get_instance_id()
				if not _original_hand_trackers.has(id):
					_original_hand_trackers[id] = [modifier, modifier.hand_tracker]
				modifier.hand_tracker = StringName(name)
		var wrist_tracker := _ensure_hand_wrist_tracker(hand)
		for node in get_tree().root.find_children("*", "XRNode3D", true, false):
			if node is XRController3D:
				continue
			var bound := str(node.tracker).to_lower()
			var node_name := str(node.name).to_lower()
			if (
				("hand_tracker" in bound and hand in bound)
				or "hand_%s" % hand in bound
				or ("hand" in node_name and hand in node_name)
			):
				var id := node.get_instance_id()
				if not _original_hand_node_trackers.has(id):
					_original_hand_node_trackers[id] = [node, node.tracker]
				node.tracker = wrist_tracker.name
	for joint in XRHandTracker.HAND_JOINT_MAX:
		tracker.set_hand_joint_transform(joint, Transform3D.IDENTITY)
		tracker.set_hand_joint_radius(joint, 0.01)
		tracker.set_hand_joint_flags(joint, _JOINT_FLAGS)
	return tracker


func _ensure_hand_wrist_tracker(hand: String) -> XRPositionalTracker:
	var name := "agent/hand_%s" % hand
	var existing := XRServer.get_tracker(StringName(name))
	if existing is XRPositionalTracker:
		return existing
	var tracker := XRPositionalTracker.new()
	tracker.name = StringName(name)
	tracker.description = "Magic Lantern synthetic %s wrist" % hand
	XRServer.add_tracker(tracker)
	_owned_trackers[name] = tracker
	return tracker


func _sync_hand_wrist(tracker: XRHandTracker) -> void:
	if not _runtime_active():
		return
	var hand := "left" if "left" in str(tracker.name) else "right"
	var wrist := _ensure_hand_wrist_tracker(hand)
	var transform := tracker.get_hand_joint_transform(XRHandTracker.HAND_JOINT_WRIST)
	wrist.set_pose(
		&"default", transform, Vector3.ZERO, Vector3.ZERO, XRPose.XR_TRACKING_CONFIDENCE_HIGH
	)


func _hand_gesture(msg: Dictionary) -> Dictionary:
	var hand := str(msg.get("hand", ""))
	if not ["left", "right"].has(hand):
		return _failure("hand_gesture hand must be left or right")
	var gesture := str(msg.get("gesture", msg.get("preset", "")))
	if not ["open", "fist", "pinch", "poke", "grab"].has(gesture):
		return _failure("hand_gesture must be open, fist, pinch, poke, or grab")
	var strength := clampf(float(msg.get("strength", 1.0)), 0.0, 1.0)
	var tracker := _ensure_hand_tracker(hand)
	_apply_hand_gesture(tracker, gesture, strength)
	return {
		"ok": true,
		"hand": hand,
		"gesture": gesture,
		"strength": strength,
		"joint_count": XRHandTracker.HAND_JOINT_MAX
	}


func _apply_hand_gesture(tracker: XRHandTracker, gesture: String, strength: float) -> void:
	for joint in XRHandTracker.HAND_JOINT_MAX:
		_set_joint(tracker, joint, Transform3D.IDENTITY)
	var finger_bases := [6, 11, 16, 21]
	for finger_index in 4:
		var base: int = finger_bases[finger_index]
		var curl := strength if gesture in ["fist", "grab"] else 0.0
		if gesture == "poke" and finger_index > 0:
			curl = 1.0
		if gesture == "pinch" and finger_index > 0:
			curl = strength * 0.35
		var x := (finger_index - 1.5) * 0.018
		_set_joint(tracker, base, Transform3D(Basis.IDENTITY, Vector3(x, 0.0, -0.025)))
		for offset in [1, 2, 3, 4]:
			var length := 0.032 if offset == 1 else 0.022
			var basis := Basis(Vector3.RIGHT, -curl * (1.1 if offset < 4 else 0.4))
			_set_joint(tracker, base + offset, Transform3D(basis, Vector3(0.0, 0.0, -length)))
	var open_thumb := Vector3(-0.035, 0.0, -0.075)
	var open_index := Vector3(-0.005, 0.0, -0.115)
	var pinch_point := Vector3(-0.018, 0.0, -0.09)
	var pinch_strength := strength if gesture == "pinch" else 0.0
	_set_joint(
		tracker,
		XRHandTracker.HAND_JOINT_THUMB_TIP,
		Transform3D(Basis.IDENTITY, open_thumb.lerp(pinch_point, pinch_strength))
	)
	_set_joint(
		tracker,
		XRHandTracker.HAND_JOINT_INDEX_FINGER_TIP,
		Transform3D(Basis.IDENTITY, open_index.lerp(pinch_point, pinch_strength))
	)
	if gesture in ["fist", "grab"]:
		var curled := Transform3D(
			Basis(Vector3.RIGHT, -1.4 * strength), Vector3(-0.01, -0.015, -0.05)
		)
		_set_joint(tracker, XRHandTracker.HAND_JOINT_THUMB_TIP, curled)
		_set_joint(tracker, XRHandTracker.HAND_JOINT_INDEX_FINGER_TIP, curled)
	_sync_hand_wrist(tracker)


func _set_hand_joints(msg: Dictionary) -> Dictionary:
	var hand := str(msg.get("hand", ""))
	if not ["left", "right"].has(hand):
		return _failure("set_hand_joints hand must be left or right")
	var joints: Variant = msg.get("joints")
	if not joints is Dictionary or joints.is_empty():
		return _failure("set_hand_joints requires a non-empty joints dictionary")
	var tracker := _ensure_hand_tracker(hand)
	var applied: Array = []
	for key in joints:
		var joint := _joint_index(str(key))
		if joint < 0 or joint >= XRHandTracker.HAND_JOINT_MAX:
			return _failure("unknown hand joint '%s'" % key)
		var parsed: Variant = _joint_transform(joints[key])
		if parsed == null:
			return _failure("joint '%s' needs position and/or quaternion" % key)
		_set_joint(tracker, joint, parsed)
		applied.append(joint)
	_sync_hand_wrist(tracker)
	return {"ok": true, "hand": hand, "joints": applied}


func _joint_transform(value: Variant) -> Variant:
	if value is Transform3D:
		return value
	if value is Dictionary:
		var current := Transform3D.IDENTITY
		if value.has("position"):
			if not _is_vec3(value["position"]):
				return null
			current.origin = _to_vector3(value["position"], Vector3.ZERO)
		if value.has("quaternion"):
			if not _is_quat(value["quaternion"]):
				return null
			current.basis = Basis(
				_to_quaternion(value["quaternion"], Quaternion.IDENTITY).normalized()
			)
		if value.has("position") or value.has("quaternion"):
			return current
	return null


func _set_joint(tracker: XRHandTracker, joint: int, transform: Transform3D) -> void:
	tracker.set_hand_joint_transform(joint, transform)
	tracker.set_hand_joint_flags(joint, _JOINT_FLAGS)


func _read_hands(msg: Dictionary) -> Dictionary:
	var requested := str(msg.get("hand", "all"))
	if not ["all", "left", "right"].has(requested):
		return _failure("read_hands hand must be all, left, or right")
	var hands := {}
	for hand in ["left", "right"]:
		if requested != "all" and requested != hand:
			continue
		var tracker := _existing_hand_tracker(hand)
		hands[hand] = _serialize_hand(tracker)
	return {"ok": true, "hands": hands}


func _existing_hand_tracker(hand: String) -> XRHandTracker:
	for name in [
		"agent/hand_%s_joints" % hand, "agent/hand_%s" % hand, "/user/hand_tracker/%s" % hand
	]:
		var tracker := XRServer.get_tracker(StringName(name))
		if tracker is XRHandTracker:
			return tracker
	return null


func _serialize_hand(tracker: XRHandTracker) -> Dictionary:
	if tracker == null:
		return {"has_tracking_data": false, "joints": {}}
	var joints := {}
	for joint in XRHandTracker.HAND_JOINT_MAX:
		joints[str(joint)] = _transform_dict(tracker.get_hand_joint_transform(joint))
	var thumb := tracker.get_hand_joint_transform(XRHandTracker.HAND_JOINT_THUMB_TIP).origin
	var index := tracker.get_hand_joint_transform(XRHandTracker.HAND_JOINT_INDEX_FINGER_TIP).origin
	return {
		"has_tracking_data": tracker.has_tracking_data,
		"wrist_pose":
		_transform_dict(tracker.get_hand_joint_transform(XRHandTracker.HAND_JOINT_WRIST)),
		"pinch_distance": thumb.distance_to(index),
		"joints": joints,
	}


func _joint_index(key: String) -> int:
	if key.is_valid_int():
		return int(key)
	var normalized := key.to_lower().replace("hand_joint_", "")
	var names := [
		"palm",
		"wrist",
		"thumb_metacarpal",
		"thumb_phalanx_proximal",
		"thumb_phalanx_distal",
		"thumb_tip",
		"index_finger_metacarpal",
		"index_finger_phalanx_proximal",
		"index_finger_phalanx_intermediate",
		"index_finger_phalanx_distal",
		"index_finger_tip",
		"middle_finger_metacarpal",
		"middle_finger_phalanx_proximal",
		"middle_finger_phalanx_intermediate",
		"middle_finger_phalanx_distal",
		"middle_finger_tip",
		"ring_finger_metacarpal",
		"ring_finger_phalanx_proximal",
		"ring_finger_phalanx_intermediate",
		"ring_finger_phalanx_distal",
		"ring_finger_tip",
		"pinky_finger_metacarpal",
		"pinky_finger_phalanx_proximal",
		"pinky_finger_phalanx_intermediate",
		"pinky_finger_phalanx_distal",
		"pinky_finger_tip",
	]
	return names.find(normalized)


func release_control(target: String = "all") -> Dictionary:
	if not ["all", "head", "left", "right", "hands", "gaze"].has(target):
		return _failure("release_control target is invalid")
	if target in ["all", "head"]:
		_head_override_active = false
		_motions.erase("head")
	for hand in ["left", "right"]:
		if target in ["all", hand]:
			_motions.erase(hand)
	for id in _original_controller_trackers.keys():
		var entry: Array = _original_controller_trackers[id]
		if is_instance_valid(entry[0]):
			entry[0].tracker = entry[1]
	_original_controller_trackers.clear()
	for id in _original_hand_trackers.keys():
		var entry: Array = _original_hand_trackers[id]
		if is_instance_valid(entry[0]):
			entry[0].hand_tracker = entry[1]
	_original_hand_trackers.clear()
	for id in _original_hand_node_trackers.keys():
		var entry: Array = _original_hand_node_trackers[id]
		if is_instance_valid(entry[0]):
			entry[0].tracker = entry[1]
	_original_hand_node_trackers.clear()
	if target == "all":
		_pulses.clear()
		for name in _owned_trackers:
			var tracker: XRTracker = _owned_trackers[name]
			if tracker != null:
				XRServer.remove_tracker(tracker)
		_owned_trackers.clear()
	return {"ok": true, "released": target}


func _exit_tree() -> void:
	if target_exists():
		release_control("all")


func target_exists() -> bool:
	return is_inside_tree() or not _owned_trackers.is_empty()


func _hand_for_tracker(tracker: String) -> String:
	return "left" if tracker == "left_hand" else "right"


func _bind_failure(tracker: String) -> Dictionary:
	return _failure(
		(
			(
				"no XRController3D bound to tracker '%s' "
				+ "(F-012: silent no-op injection is a failure, never a pass)"
			)
			% tracker
		)
	)


func _failure(message: String) -> Dictionary:
	push_warning("openxr_operator inject: " + message)
	return {"ok": false, "tier": "a3", "error": message}


func _is_vec3(value: Variant) -> bool:
	return (value is Vector3) or (value is Array and value.size() == 3)


func _to_vector3(value: Variant, default: Vector3) -> Vector3:
	if value is Array and value.size() == 3:
		return Vector3(float(value[0]), float(value[1]), float(value[2]))
	if value is Vector3:
		return value
	return default


func _is_quat(value: Variant) -> bool:
	return (value is Quaternion) or (value is Array and value.size() == 4)


func _to_quaternion(value: Variant, default: Quaternion) -> Quaternion:
	if value is Array and value.size() == 4:
		return Quaternion(float(value[0]), float(value[1]), float(value[2]), float(value[3]))
	if value is Quaternion:
		return value
	return default


func _vec_array(value: Vector3) -> Array:
	return [value.x, value.y, value.z]


func _quat_array(value: Quaternion) -> Array:
	return [value.x, value.y, value.z, value.w]


func _transform_dict(value: Transform3D) -> Dictionary:
	return {
		"position": _vec_array(value.origin),
		"quaternion": _quat_array(value.basis.get_rotation_quaternion())
	}
