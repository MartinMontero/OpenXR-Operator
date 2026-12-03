extends Node
## Reusable Godot AR/VR passthrough setup for creator projects.
##
## This follows Godot's AR / Passthrough guide. It never claims that AR is
## available unless the initialized XR interface advertises ALPHA_BLEND or
## ADDITIVE. Device export settings and physical passthrough remain the
## creator's engine/runtime responsibility.

@export_node_path("WorldEnvironment") var environment_path := NodePath("../WorldEnvironment")

var last_error := ""


static func choose_ar_blend_mode(modes: Array) -> int:
	if XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND in modes:
		return XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND
	if XRInterface.XR_ENV_BLEND_MODE_ADDITIVE in modes:
		return XRInterface.XR_ENV_BLEND_MODE_ADDITIVE
	return -1


func switch_to_ar() -> bool:
	var xr := XRServer.primary_interface
	if xr == null or not xr.is_initialized():
		return _fail("AR is unavailable: the XR interface is not initialized")
	var mode := choose_ar_blend_mode(xr.get_supported_environment_blend_modes())
	if mode < 0:
		return _fail("AR is unavailable: the XR runtime supports neither ALPHA_BLEND nor ADDITIVE")
	if not _has_environment():
		return _fail(_environment_error())
	xr.environment_blend_mode = mode
	if int(xr.environment_blend_mode) != mode:
		return _fail("AR is unavailable: the XR runtime rejected the requested blend mode")
	_apply_ar_environment(mode)
	last_error = ""
	return true


func switch_to_vr() -> bool:
	var xr := XRServer.primary_interface
	if xr == null or not xr.is_initialized():
		return _fail("VR is unavailable: the XR interface is not initialized")
	if not XRInterface.XR_ENV_BLEND_MODE_OPAQUE in xr.get_supported_environment_blend_modes():
		return _fail("VR is unavailable: the XR runtime does not support OPAQUE mode")
	if not _has_environment():
		return _fail(_environment_error())
	xr.environment_blend_mode = XRInterface.XR_ENV_BLEND_MODE_OPAQUE
	if int(xr.environment_blend_mode) != XRInterface.XR_ENV_BLEND_MODE_OPAQUE:
		return _fail("VR is unavailable: the XR runtime rejected OPAQUE mode")
	_apply_vr_environment()
	last_error = ""
	return true


func get_ar_status() -> Dictionary:
	var xr := XRServer.primary_interface
	var initialized := xr != null and xr.is_initialized()
	var modes: Array = []
	if initialized:
		modes = xr.get_supported_environment_blend_modes()
	var ar_modes: Array = []
	for mode in modes:
		if (
			int(mode)
			in [
				XRInterface.XR_ENV_BLEND_MODE_ADDITIVE,
				XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND,
			]
		):
			ar_modes.append(mode)
	var current_mode := int(xr.get_environment_blend_mode()) if initialized else -1
	return {
		"xr_initialized": initialized,
		"interface_name": xr.get_name() if xr != null else "none",
		"ar_supported": initialized and choose_ar_blend_mode(modes) >= 0,
		"supported_blend_modes": _blend_labels(modes),
		"ar_blend_modes": _blend_labels(ar_modes),
		"current_blend_mode": _blend_label(current_mode) if initialized else "NONE",
		"ar_blend_active":
		(
			initialized
			and (
				current_mode
				in [
					XRInterface.XR_ENV_BLEND_MODE_ADDITIVE,
					XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND,
				]
			)
		),
		"transparent_background": get_viewport().transparent_bg,
		"environment_configured": _has_environment(),
		"last_error": last_error,
	}


func _apply_ar_environment(mode: int) -> void:
	if not _has_environment():
		return
	get_viewport().transparent_bg = mode == XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND
	var environment := _world_environment().environment
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.0, 0.0, 0.0, 0.0)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR


func _apply_vr_environment() -> void:
	if not _has_environment():
		return
	get_viewport().transparent_bg = false
	var environment := _world_environment().environment
	environment.background_mode = Environment.BG_SKY
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_BG


func _world_environment() -> WorldEnvironment:
	return get_node_or_null(environment_path) as WorldEnvironment


func _has_environment() -> bool:
	var world := _world_environment()
	return world != null and world.environment != null


func _environment_error() -> String:
	return "Add a WorldEnvironment with an Environment resource and set environment_path"


func _blend_labels(modes: Array) -> Array:
	var labels: Array = []
	for mode in modes:
		labels.append(_blend_label(int(mode)))
	return labels


func _blend_label(value: int) -> String:
	match value:
		XRInterface.XR_ENV_BLEND_MODE_ADDITIVE:
			return "ADDITIVE"
		XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND:
			return "ALPHA_BLEND"
		XRInterface.XR_ENV_BLEND_MODE_OPAQUE:
			return "OPAQUE"
		_:
			return "UNKNOWN"


func _fail(message: String) -> bool:
	last_error = message
	return false
