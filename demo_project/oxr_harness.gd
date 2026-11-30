## Demo launcher compatibility shim. The production plugin autoload assembles
## server+capture+inject+editor_bridge; this only supplies the explicit
## --oxr-harness fallback when editor plugins are unavailable.
extends Node

const Server = preload("res://addons/openxr_operator/server.gd")


func _ready() -> void:
	var wanted := EngineDebugger.is_active() or OS.get_cmdline_args().has("--oxr-harness")
	if not wanted:
		return
	if get_tree().root.get_node_or_null("OpenXROperatorServer") != null:
		print("oxr_harness: using production OpenXROperatorServer autoload")
		return
	var server := Server.new()
	get_tree().root.add_child.call_deferred(server)
	print("oxr_harness: started production server fallback")
