## Small, explicit custom-tool surface used by the demo and integration tests.
extends Node

const _SUMMARY_SCHEMA := {
	"type": "object",
	"properties": {},
	"additionalProperties": false,
}
const _AR_MODE_SCHEMA := {
	"type": "object",
	"properties": {"mode": {"type": "string", "enum": ["ar", "vr"]}},
	"required": ["mode"],
	"additionalProperties": false,
}


func _ready() -> void:
	add_to_group("magic_lantern_tools")


func get_magic_lantern_tools() -> Array:
	return [
		{
			"name": "get_stage_summary",
			"description": "Read the demo label and controller poses without changing the scene.",
			"mutating": false,
			"parameters": _SUMMARY_SCHEMA,
		},
		{
			"name": "reset_demo_stage",
			"description": "Reset the demo label to STATUS: IDLE and center both controllers.",
			"mutating": true,
			"parameters": _SUMMARY_SCHEMA,
		},
		{
			"name": "get_ar_status",
			"description": "Read XR runtime blend modes and whether AR passthrough is available.",
			"mutating": false,
			"parameters": _SUMMARY_SCHEMA,
		},
		{
			"name": "set_ar_blend_mode",
			"description": "Switch between AR passthrough and opaque VR after approval; report unsupported runtimes honestly.",
			"mutating": true,
			"parameters": _AR_MODE_SCHEMA,
		},
	]


func call_magic_lantern_tool(tool_name: String, args: Dictionary) -> Variant:
	match tool_name:
		"get_stage_summary":
			return _summary()
		"reset_demo_stage":
			var label := get_parent().get_node_or_null("StatusLabel") as Label
			if label != null:
				label.text = "STATUS: IDLE"
			for path in ["World/XROrigin/ControllerLeft", "World/XROrigin/ControllerRight"]:
				var controller := get_parent().get_node_or_null(path) as XRController3D
				if controller != null:
					controller.transform = Transform3D.IDENTITY
			return _summary()
		"get_ar_status":
			return _ar_status()
		"set_ar_blend_mode":
			return _set_ar_blend_mode(str(args.get("mode", "")))
		_:
			return {"error": "unknown demo tool: %s" % tool_name}


func _ar_starter() -> Node:
	return get_parent().get_node_or_null("ARStarter")


func _ar_status() -> Dictionary:
	var starter := _ar_starter()
	if starter == null:
		return {"ok": false, "error": "ARStarter is not present in the demo scene"}
	var status: Dictionary = starter.call("get_ar_status")
	status["ok"] = true
	return status


func _set_ar_blend_mode(mode: String) -> Dictionary:
	var starter := _ar_starter()
	if starter == null:
		return {"ok": false, "error": "ARStarter is not present in the demo scene"}
	var enabled := false
	if mode == "ar":
		enabled = bool(starter.call("switch_to_ar"))
	elif mode == "vr":
		enabled = bool(starter.call("switch_to_vr"))
	else:
		return {"ok": false, "error": "mode must be 'ar' or 'vr'"}
	var status: Dictionary = starter.call("get_ar_status")
	status["ok"] = enabled
	return status


func _summary() -> Dictionary:
	var label := get_parent().get_node_or_null("StatusLabel") as Label
	var positions := {}
	for hand in ["Left", "Right"]:
		var controller := (
			get_parent().get_node_or_null("World/XROrigin/Controller%s" % hand) as XRController3D
		)
		if controller != null:
			var point := controller.transform.origin
			positions[hand.to_lower()] = [point.x, point.y, point.z]
	return {
		"status": label.text if label != null else "",
		"controller_positions": positions,
	}
