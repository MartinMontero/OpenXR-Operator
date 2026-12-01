## Authenticated loopback WebSocket command server — wire protocol v4.
##
## Contract: docs/contracts/wire-protocol.md (FROZEN — orchestrator-owned).
## Constants: addon/openxr_operator/protocol.gd (same freeze). This file may
## not change bind, port, limits, or auth semantics; those live in the
## contract. Card: W2-01-addon-server (F-001, F-017, F-027, S-02, S-16;
## audit TC-SEC-001, TC-SEC-002).
##
## S-16 auth nits, as specified — no more, no less:
##   - The first frame on every connection MUST be
##     {"cmd":"auth","token":"<64 hex>","protocol":4}. Exactly one attempt.
##   - 2-second deadline from connect; close 1008 on expiry or failure.
##   - Token compare is constant-time (_constant_time_equal).
##   - Nothing dispatches pre-auth, including error messages that would
##     confirm command names: pre-auth violations close with 1008 and no
##     reply body.
##   - Post-auth, an unknown or unregistered command gets an explicit error
##     reply and the connection stays up.
##
## S-02 token handling: 32 random bytes as 64 lowercase hex chars at
## user://openxr_operator.token, generated if absent. The token is never
## logged and never appears in any reply or artifact.
## P3-12 honesty: this file asks for 0o600 on the token file. That maps to a
## real syscall on Linux/macOS; on Windows there is no chmod 0600 equivalent
## through Godot and the call is a no-op — protection there is whatever the
## user-profile ACLs already provide. That is all this file claims.
##
## Test-only knobs: the five `var *_ms / max_*` limits below exist so the
## exit-gate tests can use shortened values (stated as such in the tests).
## They are settable only from code in this process — never from the wire,
## never from project settings — and default to the contract values.
extends Node

const Protocol = preload("res://addons/openxr_operator/protocol.gd")
const Capture = preload("res://addons/openxr_operator/capture.gd")
const Inject = preload("res://addons/openxr_operator/inject.gd")
const Spatial = preload("res://addons/openxr_operator/spatial.gd")
const UIInspector = preload("res://addons/openxr_operator/ui_inspector.gd")
const EditorBridge = preload("res://addons/openxr_operator/editor_bridge.gd")

const CLOSE_POLICY_VIOLATION := 1008
const CLOSE_TOO_BIG := 1009
const CLOSE_IDLE := 1001
const _RATE_WINDOW_MS := 1000
const _MAX_TREE_CHILDREN := 256
const _TOKEN_HEX_LEN := 64
const _PACKED_JSON_ARRAY_TYPES := [
	TYPE_PACKED_BYTE_ARRAY,
	TYPE_PACKED_INT32_ARRAY,
	TYPE_PACKED_INT64_ARRAY,
	TYPE_PACKED_FLOAT32_ARRAY,
	TYPE_PACKED_FLOAT64_ARRAY,
	TYPE_PACKED_STRING_ARRAY,
	TYPE_PACKED_VECTOR2_ARRAY,
	TYPE_PACKED_VECTOR3_ARRAY,
	TYPE_PACKED_COLOR_ARRAY,
]

var max_frame_bytes: int = Protocol.MAX_FRAME_BYTES
var max_peers: int = Protocol.MAX_PEERS
var max_msgs_per_sec: int = Protocol.MAX_MSGS_PER_SEC
var auth_deadline_ms: int = Protocol.AUTH_DEADLINE_MS
var idle_timeout_ms: int = Protocol.IDLE_TIMEOUT_MS

var _tcp := TCPServer.new()
var _peers: Array[_Peer] = []
var _token := ""
## Extra command handlers registered by sibling modules (capture, inject,
## editor bridge). cmd -> Callable(msg: Dictionary) -> Dictionary reply body.
var _handlers: Dictionary = {}
# Dispatch serialization (see _enqueue_dispatch): async handlers must not
# interleave replies.
var _queue: Array = []
var _draining := false


class _Peer:
	var ws: WebSocketPeer
	var authed := false
	var auth_attempted := false
	var connected_ms := 0
	var last_msg_ms := 0
	var msg_window_ms: Array[int] = []
	# Deferred close: a close requested mid-frame is executed on the next
	# poll so a just-sent reply (e.g. the F-027 protocol-mismatch message)
	# is flushed to the wire before the close frame.
	var pending_close: Array = []


func _ready() -> void:
	_ensure_token()
	var err := _tcp.listen(Protocol.PORT, Protocol.BIND)
	if err != OK:
		push_error(
			"openxr_operator: cannot bind %s:%d (err %d)" % [Protocol.BIND, Protocol.PORT, err]
		)
		return
	print("openxr_operator: command server listening on %s:%d" % [Protocol.BIND, Protocol.PORT])
	for module in [
		Capture.new(), Inject.new(), Spatial.new(), UIInspector.new(), EditorBridge.new()
	]:
		add_child(module)
		module.register_on(self)


func _exit_tree() -> void:
	for peer in _peers:
		if peer.ws.get_ready_state() != WebSocketPeer.STATE_CLOSED:
			peer.ws.close(1001, "server shutting down")
	_peers.clear()
	_tcp.stop()


## Registers a handler for a command implemented by a sibling module.
func register_command(cmd: String, handler: Callable) -> void:
	_handlers[cmd] = handler


## Test introspection: whether the listener is bound. No state beyond this
## is exposed; the token never leaves this object except by file.
func is_listening() -> bool:
	return _tcp.is_listening()


func _process(_delta: float) -> void:
	_accept_pending()
	var now := Time.get_ticks_msec()
	for peer in _peers.duplicate():
		_poll_peer(peer, now)


# -- connection lifecycle ---------------------------------------------------


func _accept_pending() -> void:
	while _tcp.is_connection_available():
		var stream := _tcp.take_connection()
		if _peers.size() >= max_peers:
			# No handshake, no reply: the peer is rejected outright.
			stream.disconnect_from_host()
			continue
		var ws := WebSocketPeer.new()
		# Inbound buffer holds twice the contract maximum so the size gate
		# (close 1009) is ours, not the library's.
		ws.inbound_buffer_size = max_frame_bytes * 2 + 1024
		var peer := _Peer.new()
		peer.ws = ws
		peer.connected_ms = Time.get_ticks_msec()
		peer.last_msg_ms = peer.connected_ms
		if ws.accept_stream(stream) != OK:
			stream.disconnect_from_host()
			continue
		_peers.append(peer)


func _poll_peer(peer: _Peer, now: int) -> void:
	peer.ws.poll()
	var state := peer.ws.get_ready_state()
	if state == WebSocketPeer.STATE_CLOSED:
		_peers.erase(peer)
		return
	# A close requested on an earlier frame executes now that any reply has
	# had a full poll cycle to flush. No further packets are processed.
	if not peer.pending_close.is_empty():
		if state == WebSocketPeer.STATE_OPEN:
			peer.ws.close(peer.pending_close[0], peer.pending_close[1])
		return
	if state != WebSocketPeer.STATE_OPEN:
		return
	while peer.ws.get_available_packet_count() > 0:
		var pkt := peer.ws.get_packet()
		_on_packet(peer, pkt, now)
		if not peer.pending_close.is_empty():
			break
	if not peer.authed and now - peer.connected_ms > auth_deadline_ms:
		_close(peer, CLOSE_POLICY_VIOLATION, "auth deadline")
	elif peer.authed and now - peer.last_msg_ms > idle_timeout_ms:
		_close(peer, CLOSE_IDLE, "idle timeout")


func _close(peer: _Peer, code: int, reason: String) -> void:
	# Defer to the next poll so any reply queued this frame flushes first
	# (see _Peer.pending_close). First close requested wins.
	if peer.pending_close.is_empty():
		peer.pending_close = [code, reason]


func _send(peer: _Peer, body: Dictionary) -> void:
	if peer.ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		peer.ws.send_text(JSON.stringify(body))


# -- limits and framing -------------------------------------------------------


func _on_packet(peer: _Peer, pkt: PackedByteArray, now: int) -> void:
	if pkt.size() > max_frame_bytes:
		_close(peer, CLOSE_TOO_BIG, "frame too large")
		return
	while not peer.msg_window_ms.is_empty() and now - peer.msg_window_ms[0] > _RATE_WINDOW_MS:
		peer.msg_window_ms.remove_at(0)
	if peer.msg_window_ms.size() >= max_msgs_per_sec:
		_close(peer, CLOSE_POLICY_VIOLATION, "rate limit")
		return
	peer.msg_window_ms.append(now)
	peer.last_msg_ms = now
	var parsed: Variant = JSON.parse_string(pkt.get_string_from_utf8())
	if typeof(parsed) != TYPE_DICTIONARY or not parsed.has("cmd"):
		if peer.authed and parsed is Dictionary and parsed.has("id"):
			_reply(peer, parsed, {"ok": false, "error": "malformed frame"})
		else:
			_close(peer, CLOSE_POLICY_VIOLATION, "malformed frame")
		return
	var msg: Dictionary = parsed
	if not peer.authed:
		_handle_pre_auth(peer, msg)
		return
	_enqueue_dispatch(peer, msg)


# -- auth (S-16: exactly this, no more, no less) -------------------------------


func _handle_pre_auth(peer: _Peer, msg: Dictionary) -> void:
	if peer.auth_attempted:
		_close(peer, CLOSE_POLICY_VIOLATION, "one auth attempt")
		return
	if msg.get("cmd") != "auth":
		# Nothing dispatches pre-auth — not even an error naming the command.
		_close(peer, CLOSE_POLICY_VIOLATION, "auth required")
		return
	peer.auth_attempted = true
	var proto: Variant = msg.get("protocol")
	if proto == null or int(proto) != Protocol.PROTOCOL_VERSION:
		# F-027: protocol mismatch closes with a clear message. The auth
		# command itself may be answered; no other command name is confirmed.
		_reply(
			peer,
			msg,
			{
				"ok": false,
				"protocol": Protocol.PROTOCOL_VERSION,
				"error": "protocol mismatch: server speaks protocol %d" % Protocol.PROTOCOL_VERSION,
			}
		)
		_close(peer, CLOSE_POLICY_VIOLATION, "protocol mismatch")
		return
	var token := str(msg.get("token", ""))
	if not _constant_time_equal(token, _token):
		_reply(peer, msg, {"ok": false, "error": "authentication failed"})
		_close(peer, CLOSE_POLICY_VIOLATION, "bad auth")
		return
	peer.authed = true
	_reply(peer, msg, {"ok": true, "protocol": Protocol.PROTOCOL_VERSION})


func _constant_time_equal(a: String, b: String) -> bool:
	# Fixed-work compare: every byte of both inputs is visited; the loop does
	# not exit early on a mismatch.
	var diff: int = abs(a.length() - b.length())
	var n: int = maxi(a.length(), b.length())
	for i in n:
		diff |= (
			(a.unicode_at(mini(i, a.length() - 1)) if a.length() > 0 else 0)
			^ (b.unicode_at(mini(i, b.length() - 1)) if b.length() > 0 else 0)
		)
	return diff == 0


# -- dispatch (post-auth only) -------------------------------------------------


func _enqueue_dispatch(peer: _Peer, msg: Dictionary) -> void:
	_queue.append([peer, msg])
	if not _draining:
		Callable(self, "_drain_queue").call()


func _drain_queue() -> void:
	_draining = true
	while not _queue.is_empty():
		var item: Array = _queue.pop_front()
		await _execute(item[0], item[1])
	_draining = false


func _execute(peer: _Peer, msg: Dictionary) -> void:
	if peer.ws.get_ready_state() != WebSocketPeer.STATE_OPEN:
		return  # peer is gone; its close is handled by the poll loop
	var cmd := str(msg.get("cmd"))
	match cmd:
		"ping":
			_reply(peer, msg, {"ok": true})
		"scene_tree":
			_cmd_scene_tree(peer, msg)
		"xr_state":
			_cmd_xr_state(peer, msg)
		"list_custom_tools":
			_reply(peer, msg, _list_custom_tools())
		"call_custom_tool":
			_reply(peer, msg, _call_custom_tool(msg))
		"get_property":
			_cmd_get_property(peer, msg)
		"set_property":
			_cmd_set_property(peer, msg)
		"restart_scene":
			_cmd_restart_scene(peer, msg)
		"auth":
			# One auth attempt per connection (S-16): a second attempt,
			# even post-auth, closes 1008.
			_close(peer, CLOSE_POLICY_VIOLATION, "one auth attempt")
		_:
			if _handlers.has(cmd):
				# Handlers may be coroutines (capture); plain Dictionaries
				# pass through await unchanged.
				@warning_ignore("redundant_await")
				var body: Variant = await _handlers[cmd].call(msg)
				if body is Dictionary:
					_reply(peer, msg, body)
				else:
					_reply(
						peer,
						msg,
						{
							"ok": false,
							"error": "handler for %s returned no reply" % cmd,
						}
					)
			else:
				_reply(
					peer,
					msg,
					{
						"ok": false,
						"error": "unknown or unavailable command: %s" % cmd,
					}
				)


func _reply(peer: _Peer, msg: Dictionary, body: Dictionary) -> void:
	# F-017: every request carries "id"; every reply echoes it. Godot's JSON
	# parser widens all numbers to float; re-narrow integral ids so the wire
	# carries "id":41, not "id":41.0.
	var id: Variant = msg.get("id")
	if id is float and id == floorf(id):
		id = int(id)
	body["id"] = id
	_send(peer, body)


func _cmd_xr_state(peer: _Peer, msg: Dictionary) -> void:
	var xr := XRServer.primary_interface
	var initialized := xr != null and xr.is_initialized()
	var blend_value := int(xr.get_environment_blend_mode()) if initialized else 0
	var play_area_value := int(xr.get_play_area_mode()) if initialized else 0
	var refresh_rate := 0.0
	if xr != null and _has_property(xr, "display_refresh_rate"):
		refresh_rate = float(xr.get("display_refresh_rate"))
	var head_pose := {}
	var camera := get_tree().root.get_viewport().get_camera_3d()
	if camera == null:
		for candidate in get_tree().root.find_children("*", "XRCamera3D", true, false):
			camera = candidate as XRCamera3D
			break
	if camera != null:
		head_pose = {
			"position": _vector3_array(camera.global_position),
			"quaternion":
			_quaternion_array(camera.global_transform.basis.get_rotation_quaternion()),
			"node_path": str(camera.get_path()),
		}
	var trackers := {}
	for tracker_name in XRServer.get_trackers(XRServer.TRACKER_ANY):
		var tracker: XRTracker = XRServer.get_tracker(tracker_name)
		if tracker != null:
			trackers[str(tracker_name)] = {
				"name": str(tracker.name),
				"type": tracker.type,
				"description": tracker.description,
			}
	_reply(
		peer,
		msg,
		{
			"ok": true,
			"state":
			{
				"xr_initialized": initialized,
				"interface_name": xr.get_name() if xr != null else "none",
				"use_xr": get_tree().root.use_xr,
				"environment_blend_mode": _blend_label(blend_value),
				"environment_blend_mode_value": blend_value,
				"play_area_mode": _play_area_label(play_area_value),
				"play_area_mode_value": play_area_value,
				"refresh_rate": refresh_rate,
				"fps": float(Engine.get_frames_per_second()),
				"frame_count": Engine.get_process_frames(),
				"process_time_ms": Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
				"physics_time_ms":
				Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0,
				"head_pose": head_pose,
				"trackers": trackers,
			},
		}
	)


func _blend_label(value: int) -> String:
	match value:
		1:
			return "ADDITIVE"
		2:
			return "ALPHA_BLEND"
		_:
			return "OPAQUE"


func _play_area_label(value: int) -> String:
	match value:
		1:
			return "3DOF"
		2:
			return "SITTING"
		3:
			return "ROOMSCALE"
		4:
			return "STAGE"
		_:
			return "UNKNOWN"


func _vector3_array(value: Vector3) -> Array:
	return [value.x, value.y, value.z]


func _quaternion_array(value: Quaternion) -> Array:
	return [value.x, value.y, value.z, value.w]


func _aabb_dict(value: AABB) -> Dictionary:
	return {"position": _vector3_array(value.position), "size": _vector3_array(value.size)}


func _cmd_scene_tree(peer: _Peer, msg: Dictionary) -> void:
	var root_path := str(msg.get("root", "/root"))
	var depth := int(msg.get("depth", 6))
	var node := get_node_or_null(NodePath(root_path))
	if node == null:
		_reply(peer, msg, {"ok": false, "error": "no node at %s" % root_path})
		return
	_reply(peer, msg, {"ok": true, "tree": _serialize_node(node, depth)})


func _serialize_node(node: Node, depth: int) -> Dictionary:
	var out := {
		"name": node.name,
		"class": node.get_class(),
		"path": str(node.get_path()),
		"visible": _node_visible(node),
		"groups": node.get_groups().map(func(g): return str(g)),
		"children": [],
		"children_truncated": 0,
	}
	if _has_property(node, "text"):
		out["text"] = node.get("text")
	if node is Node3D:
		out["position"] = _vector3_array(node.position)
		out["global_position"] = _vector3_array(node.global_position)
		out["quaternion"] = _quaternion_array(node.global_transform.basis.get_rotation_quaternion())
		if node is VisualInstance3D:
			out["aabb"] = _aabb_dict(node.global_transform * node.get_aabb())
	if node is CollisionObject3D:
		out["collision_layer"] = node.collision_layer
		out["collision_mask"] = node.collision_mask
	if node is BaseButton:
		out["disabled"] = node.disabled
		out["button_pressed"] = node.button_pressed
	if node is Range:
		out["value"] = node.value
		out["min_value"] = node.min_value
		out["max_value"] = node.max_value
	if depth > 0:
		var children: Array = out["children"]
		var count := node.get_child_count()
		for i in mini(count, _MAX_TREE_CHILDREN):
			children.append(_serialize_node(node.get_child(i), depth - 1))
		out["children_truncated"] = maxi(0, count - _MAX_TREE_CHILDREN)
	return out


func _node_visible(node: Node) -> bool:
	if _has_property(node, "visible"):
		return bool(node.get("visible"))
	return true


func _has_property(node: Object, prop: String) -> bool:
	for info in node.get_property_list():
		if info.get("name") == prop:
			return true
	return false


func _cmd_get_property(peer: _Peer, msg: Dictionary) -> void:
	var node := get_node_or_null(NodePath(str(msg.get("path", ""))))
	if node == null:
		_reply(peer, msg, {"ok": false, "error": "no node at %s" % msg.get("path")})
		return
	var prop := str(msg.get("property", ""))
	if not _has_property(node, prop):
		_reply(
			peer,
			msg,
			{
				"ok": false,
				"error": "node %s has no property %s" % [node.get_path(), prop],
			}
		)
		return
	_reply(peer, msg, {"ok": true, "value": node.get(prop)})


func _cmd_set_property(peer: _Peer, msg: Dictionary) -> void:
	var node := get_node_or_null(NodePath(str(msg.get("path", ""))))
	if node == null:
		_reply(peer, msg, {"ok": false, "error": "no node at %s" % msg.get("path")})
		return
	var prop := str(msg.get("property", ""))
	if not _has_property(node, prop):
		_reply(
			peer,
			msg,
			{
				"ok": false,
				"error": "node %s has no property %s" % [node.get_path(), prop],
			}
		)
		return
	node.set(prop, msg.get("value"))
	_reply(peer, msg, {"ok": true})


func _cmd_restart_scene(peer: _Peer, msg: Dictionary) -> void:
	var tree := get_tree()
	if tree.current_scene == null:
		_reply(
			peer,
			msg,
			{
				"ok": false,
				"error": "no current scene to restart",
			}
		)
		return
	var err := tree.reload_current_scene()
	if err != OK:
		_reply(peer, msg, {"ok": false, "error": "reload failed (err %d)" % err})
		return
	_reply(peer, msg, {"ok": true})


func _list_custom_tools() -> Dictionary:
	var tools: Array = []
	var errors: Array = []
	var names := {}
	for owner in get_tree().get_nodes_in_group("magic_lantern_tools"):
		if (
			not owner.has_method("get_magic_lantern_tools")
			or not owner.has_method("call_magic_lantern_tool")
		):
			errors.append("%s does not implement both custom-tool methods" % owner.get_path())
			continue
		var descriptors: Variant = owner.call("get_magic_lantern_tools")
		if not descriptors is Array:
			errors.append("%s returned a non-array tool list" % owner.get_path())
			continue
		for descriptor in descriptors:
			var validation := _validate_tool_descriptor(descriptor)
			if not validation.is_empty():
				errors.append("%s: %s" % [owner.get_path(), validation])
				continue
			var name := str(descriptor["name"])
			if names.has(name):
				errors.append("duplicate custom tool '%s'" % name)
				continue
			names[name] = true
			(
				tools
				. append(
					{
						"name": name,
						"description": str(descriptor["description"]),
						"mutating": descriptor.get("mutating", true),
						"parameters": descriptor["parameters"],
						"node_path": str(owner.get_path()),
					}
				)
			)
	return {"ok": true, "tools": tools, "errors": errors}


# Each early return is a distinct descriptor validation failure.
# gdlint: disable=max-returns
func _validate_tool_descriptor(descriptor: Variant) -> String:
	if not descriptor is Dictionary:
		return "tool descriptor must be a dictionary"
	var name: Variant = descriptor.get("name")
	if not name is String or name.is_empty() or name.length() > 64:
		return "tool name must be a non-empty string of at most 64 characters"
	for character in name:
		if not (character.is_valid_identifier() or character in ["-", ".", "_"]):
			return "tool name '%s' contains unsupported characters" % name
	if not descriptor.get("description") is String:
		return "tool '%s' description must be a string" % name
	if descriptor.has("mutating") and not descriptor.get("mutating") is bool:
		return "tool '%s' mutating flag must be boolean" % name
	var parameters: Variant = descriptor.get("parameters")
	if not parameters is Dictionary or parameters.get("type") != "object":
		return "tool '%s' parameters must be an object JSON Schema" % name
	return ""


func _call_custom_tool(msg: Dictionary) -> Dictionary:
	var name := str(msg.get("tool_name", msg.get("name", "")))
	var args: Variant = msg.get("arguments", msg.get("args", {}))
	if name.is_empty() or not args is Dictionary:
		return {"ok": false, "error": "call_custom_tool requires tool_name and object arguments"}
	var listing := _list_custom_tools()
	for descriptor in listing["tools"]:
		if descriptor["name"] != name:
			continue
		var argument_error := _validate_tool_arguments(descriptor["parameters"], args)
		if not argument_error.is_empty():
			return {"ok": false, "error": argument_error}
		var owner := get_node_or_null(NodePath(descriptor["node_path"]))
		if owner == null:
			return {"ok": false, "error": "custom tool owner disappeared"}
		var result: Variant = owner.call("call_magic_lantern_tool", name, args)
		return {
			"ok": true,
			"tool_name": name,
			"node_path": descriptor["node_path"],
			"mutating": descriptor["mutating"],
			"result": _json_safe(result),
		}
	return {"ok": false, "error": "unknown or invalid custom tool '%s'" % name}


func _validate_tool_arguments(
	schema: Dictionary, args: Dictionary, path: String = "arguments"
) -> String:
	var properties: Variant = schema.get("properties", {})
	if not properties is Dictionary:
		return "%s schema properties must be an object" % path
	for required in schema.get("required", []):
		if not args.has(str(required)):
			return "%s is missing required field '%s'" % [path, required]
	if schema.get("additionalProperties", true) == false:
		for key in args:
			if not properties.has(key):
				return "%s contains unknown field '%s'" % [path, key]
	for key in args:
		if not properties.has(key):
			continue
		var error := _validate_schema_value(properties[key], args[key], "%s.%s" % [path, key])
		if not error.is_empty():
			return error
	return ""


# JSON Schema types fail independently before any custom callback executes.
# gdlint: disable=max-returns
func _validate_schema_value(schema: Variant, value: Variant, path: String) -> String:
	if not schema is Dictionary:
		return "%s has an invalid schema" % path
	if schema.has("enum") and not schema["enum"].has(value):
		return "%s is not an allowed value" % path
	var expected := str(schema.get("type", ""))
	match expected:
		"object":
			if not value is Dictionary:
				return "%s must be an object" % path
			return _validate_tool_arguments(schema, value, path)
		"array":
			if not value is Array:
				return "%s must be an array" % path
			if (
				value.size() < int(schema.get("minItems", 0))
				or value.size() > int(schema.get("maxItems", value.size()))
			):
				return "%s has an invalid array length" % path
			if schema.has("items"):
				for index in value.size():
					var error := _validate_schema_value(
						schema["items"], value[index], "%s[%d]" % [path, index]
					)
					if not error.is_empty():
						return error
		"string":
			if not value is String:
				return "%s must be a string" % path
			if (
				value.length() < int(schema.get("minLength", 0))
				or value.length() > int(schema.get("maxLength", value.length()))
			):
				return "%s has an invalid string length" % path
		"number":
			if not (value is int or value is float):
				return "%s must be a number" % path
		"integer":
			if not value is int and not (value is float and value == floorf(value)):
				return "%s must be an integer" % path
		"boolean":
			if not value is bool:
				return "%s must be a boolean" % path
		"null":
			if value != null:
				return "%s must be null" % path
	if expected in ["number", "integer"]:
		if (
			value < float(schema.get("minimum", value))
			or value > float(schema.get("maximum", value))
		):
			return "%s is outside its allowed range" % path
	return ""


func _json_safe_array(value: Variant, depth: int) -> Array:
	var out: Array = []
	for item in value:
		if out.size() >= 1024:
			break
		out.append(_json_safe(item, depth + 1))
	return out


# Recursive JSON-safe conversion has one branch for each supported Variant type.
# gdlint: disable=max-returns
func _json_safe(value: Variant, depth: int = 0) -> Variant:
	if depth > 8:
		return "<truncated>"
	if typeof(value) in _PACKED_JSON_ARRAY_TYPES:
		return _json_safe_array(value, depth)
	match typeof(value):
		TYPE_NIL, TYPE_BOOL, TYPE_INT, TYPE_FLOAT, TYPE_STRING:
			return value
		TYPE_STRING_NAME, TYPE_NODE_PATH:
			return str(value)
		TYPE_VECTOR2:
			return [value.x, value.y]
		TYPE_VECTOR2I:
			return [value.x, value.y]
		TYPE_VECTOR3, TYPE_VECTOR3I:
			return [value.x, value.y, value.z]
		TYPE_VECTOR4, TYPE_VECTOR4I, TYPE_QUATERNION:
			return [value.x, value.y, value.z, value.w]
		TYPE_TRANSFORM3D:
			return {
				"position": _vector3_array(value.origin),
				"quaternion": _quaternion_array(value.basis.get_rotation_quaternion()),
			}
		TYPE_AABB:
			return _aabb_dict(value)
		TYPE_DICTIONARY:
			var out := {}
			var count := 0
			for key in value:
				if count >= 256:
					out["truncated"] = true
					break
				out[str(key)] = _json_safe(value[key], depth + 1)
				count += 1
			return out
		TYPE_ARRAY:
			var out: Array = []
			for item in value:
				if out.size() >= 1024:
					break
				out.append(_json_safe(item, depth + 1))
			return out
		TYPE_OBJECT:
			if value is Node:
				return {"node_path": str(value.get_path()), "class": value.get_class()}
			return str(value)
		_:
			return str(value)


# -- token (S-02) ---------------------------------------------------------------


func _ensure_token() -> void:
	if FileAccess.file_exists(Protocol.TOKEN_PATH):
		var f := FileAccess.open(Protocol.TOKEN_PATH, FileAccess.READ)
		if f != null:
			var existing := f.get_as_text().strip_edges()
			f.close()
			if existing.length() == _TOKEN_HEX_LEN:
				_token = existing
				return
		push_warning("openxr_operator: malformed token file; regenerating")
	var crypto := Crypto.new()
	_token = crypto.generate_random_bytes(32).hex_encode()
	var f := FileAccess.open(Protocol.TOKEN_PATH, FileAccess.WRITE)
	if f == null:
		push_error(
			"openxr_operator: cannot write token file (err %d)" % FileAccess.get_open_error()
		)
		return
	f.store_string(_token + "\n")
	f.close()
	# Best-effort 0600 (decimal 384; GDScript has no octal literal).
	# No-op on Windows; see the module docstring (P3-12).
	FileAccess.set_unix_permissions(ProjectSettings.globalize_path(Protocol.TOKEN_PATH), 384)
