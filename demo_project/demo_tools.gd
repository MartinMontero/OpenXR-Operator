## Small, explicit custom-tool surface used by the demo and integration tests.
extends Node

const _SUMMARY_SCHEMA := {
	"type": "object",
	"properties": {},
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
	]


func call_magic_lantern_tool(tool_name: String, _args: Dictionary) -> Variant:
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
		_:
			return {"error": "unknown demo tool: %s" % tool_name}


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
