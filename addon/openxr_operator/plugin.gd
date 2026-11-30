@tool
extends EditorPlugin

## Production editor endpoint. EditorInterface stays in this process; games
## communicate through the authenticated game server and EngineDebugger.
const AUTOLOAD := "OpenXROperatorServer"
const SERVER := "res://addons/openxr_operator/server.gd"
const DEBUGGER := preload("res://addons/openxr_operator/debugger_plugin.gd")

var _debugger: EditorDebuggerPlugin
var _added_autoload := false


func _enter_tree() -> void:
	if not ProjectSettings.has_setting("autoload/" + AUTOLOAD):
		add_autoload_singleton(AUTOLOAD, SERVER)
		_added_autoload = true
	_debugger = DEBUGGER.new()
	add_debugger_plugin(_debugger)


func _exit_tree() -> void:
	if _debugger != null:
		remove_debugger_plugin(_debugger)
		_debugger = null
	if _added_autoload:
		remove_autoload_singleton(AUTOLOAD)
