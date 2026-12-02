## Demo launcher compatibility shim. The production plugin autoload assembles
## server+capture+inject+editor_bridge; this only supplies the explicit
## --magic-lantern-harness fallback when editor plugins are unavailable.
extends Node

const Server = preload("res://addons/magic_lantern/server.gd")


func _ready() -> void:
	var wanted := EngineDebugger.is_active() or OS.get_cmdline_args().has("--magic-lantern-harness")
	if not wanted:
		return
	if get_tree().root.get_node_or_null("MagicLanternServer") != null:
		print("magic_lantern_harness: using production MagicLanternServer autoload")
		return
	var server := Server.new()
	get_tree().root.add_child.call_deferred(server)
	print("magic_lantern_harness: started production server fallback")
