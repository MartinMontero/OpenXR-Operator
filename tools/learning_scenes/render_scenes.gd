extends SceneTree
## Render three original, high-resolution Field Guide simulation scenes.

const Geometry = preload("res://learning_geometry.gd")
const SceneUI = preload("res://scene_ui.gd")
const W := 2400
const H := 1350

var scene: Node3D
var camera: Camera3D
var overlay: Control
var output := "res://scenario-menu.webp"
var kind := "menu"


func _initialize() -> void:
	call_deferred("_render")


func _camera(pos: Vector3, target: Vector3, fov_value: float = 48.0) -> void:
	camera = Camera3D.new()
	camera.position = pos
	camera.fov = fov_value
	scene.add_child(camera)
	camera.look_at(target, Vector3.UP)
	camera.current = true


func _point_light(pos: Vector3, color: Color, energy: float, light_range: float) -> void:
	var lamp := OmniLight3D.new()
	lamp.position = pos
	lamp.light_color = color
	lamp.light_energy = energy
	lamp.omni_range = light_range
	scene.add_child(lamp)


func _menu() -> void:
	Geometry.room_shell(scene)
	Geometry.screen(scene, "menu", Vector3(-.65, 2.05, -1.25), Vector2(4.8, 3.29), SceneUI)
	_camera(Vector3(.3, 2.25, 6.7), Vector3(-.35, 1.8, -.9), 48)
	var white := Geometry.material(Color("c0ceca"), .1, .48)
	Geometry.box(scene, Vector3(4.95, .12, .24), Vector3(-.65, .30, -1.25), white)
	var controller_pos := Vector3(1.45, 1.02, 1.55)
	Geometry.controller(scene, controller_pos, Vector3(-18, -10, -23), .88)
	var target := Vector3(1.06, 2.20, -1.14)
	Geometry.beam(
		scene,
		controller_pos + Vector3(-.15, .38, -.28),
		target,
		.011,
		Geometry.material(Color("78e0c1"), .05, .2, 1.8)
	)
	Geometry.sphere(scene, .052, target, Geometry.material(Color("f2bd72"), .05, .2, 1.8))
	for radius in [.11, .18]:
		var ring := Geometry.torus(
			scene,
			radius,
			.009,
			target + Vector3(0, 0, .008),
			Geometry.material(Color("f2bd72"), 0, .3, 1.0)
		)
		ring.rotation_degrees.x = 90
	_point_light(Vector3(1.8, 3.5, 1.8), Color("78e0c1"), .7, 7)
	overlay.anchors = {
		"kind": "menu",
		"labels": [[target, "Comfort toggle  /  ON", Color("f2bd72"), Vector2(-260, -140)]],
	}


func _place() -> void:
	Geometry.room_shell(scene, 11, 9)
	Geometry.screen(scene, "place", Vector3(-.65, 1.95, -1.1), Vector2(4.6, 3.15), SceneUI)
	Geometry.box(
		scene,
		Vector3(.16, 1.2, .16),
		Vector3(-.65, .60, -1.16),
		Geometry.material(Color("53696a"), .65, .28)
	)
	Geometry.box(
		scene,
		Vector3(1.35, .10, .85),
		Vector3(-.65, .04, -1.16),
		Geometry.material(Color("314a4c"), .4, .35)
	)
	_camera(Vector3(3.2, 3.0, 7.8), Vector3(-.2, 1.45, -.6), 49)
	var controller_pos := Vector3(1.4, 1.05, 1.6)
	Geometry.controller(scene, controller_pos, Vector3(-26, -14, -30), 1.0)
	var target := Vector3(-.65, 2.24, -.99)
	Geometry.beam(
		scene,
		controller_pos + Vector3(-.15, .38, -.28),
		target,
		.012,
		Geometry.material(Color("78e0c1"), .05, .2, 1.8)
	)
	Geometry.sphere(scene, .05, target, Geometry.material(Color("f2bd72"), .05, .2, 1.6))
	for radius in [.11, .18]:
		var ring := Geometry.torus(
			scene,
			radius,
			.009,
			target + Vector3(0, 0, .008),
			Geometry.material(Color("f2bd72"), 0, .3, 1.0)
		)
		ring.rotation_degrees.x = 90
	var path_start := Vector3(0.0, 1.0, 2.55)
	Geometry.dotted_path(
		scene, path_start, controller_pos, Geometry.material(Color("f2bd72"), .1, .28, 1.2), 13
	)
	var ghost := Geometry.controller(scene, path_start, Vector3(-16, -5, -18), .68)
	var ghost_mat := Geometry.material(Color(0.95, .74, .45, .22), .05, .5, .15)
	ghost_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	for child in ghost.get_children():
		if child is MeshInstance3D:
			child.material_override = ghost_mat
			child.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_point_light(Vector3(-1, 3.5, 1), Color("78e0c1"), .75, 7)
	_point_light(Vector3(3, 1.8, 2.4), Color("f2bd72"), .55, 5)
	overlay.anchors = {
		"kind": "place",
		"labels":
		[
			[target, "ui/chapter_play  /  PRESSED", Color("78e0c1"), Vector2(-820, -100)],
			[path_start + Vector3(0, .65, 0), "Start pose", Color("f2bd72"), Vector2(-240, -110)],
		],
	}


func _room() -> void:
	Geometry.room_shell(scene, 8.0, 6.6)
	var table_pos := Vector3(-.5, 0, -.7)
	Geometry.table(scene, table_pos)
	var object_pos := table_pos + Vector3(0, 1.12, 0)
	Geometry.placement_object(scene, object_pos)
	var teal := Geometry.material(Color("78e0c1"), .08, .25, 1.15)
	var amber := Geometry.material(Color("f2bd72"), .08, .25, 1.15)
	Geometry.outline(scene, object_pos + Vector3(0, .4, 0), Vector3(.38, .43, .38), amber)
	var surface_mat := Geometry.material(Color(0.25, .8, .67, .16), .05, .4, .15)
	surface_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	Geometry.box(scene, Vector3(2.9, .018, 1.55), table_pos + Vector3(0, 1.135, 0), surface_mat)
	var corners := [
		Vector3(-3.4, .025, -2.7),
		Vector3(3.4, .025, -2.7),
		Vector3(3.4, .025, 2.7),
		Vector3(-3.4, .025, 2.7)
	]
	for index in range(4):
		var a: Vector3 = corners[index]
		var b: Vector3 = corners[(index + 1) % 4]
		var length := a.distance_to(b)
		var dashes := int(length / .32)
		for dash in range(dashes):
			if dash % 2 == 0:
				Geometry.beam(
					scene,
					a.lerp(b, float(dash) / dashes),
					a.lerp(b, float(dash + 1) / dashes),
					.018,
					teal
				)
	# Real furniture establishes that the semantic labels belong to a usable room.
	var fabric := Geometry.material(Color("586c68"), .02, .86)
	Geometry.box(scene, Vector3(1.25, .18, 1.1), Vector3(2.25, .58, -.5), fabric)
	Geometry.box(scene, Vector3(1.25, 1.15, .18), Vector3(2.25, 1.05, -.98), fabric)
	for x in [1.78, 2.72]:
		for z in [-.88, -.12]:
			Geometry.box(
				scene,
				Vector3(.08, .55, .08),
				Vector3(x, .275, z),
				Geometry.material(Color("25373a"), .6, .35)
			)
	Geometry.box(scene, Vector3(1.65, .12, 2.1), Vector3(-2.7, .45, .7), fabric)
	Geometry.box(scene, Vector3(.20, .9, 2.1), Vector3(-3.42, .83, .7), fabric)
	_camera(Vector3(7.4, 6.3, 8.2), Vector3(-.15, .65, -.15), 48)
	_point_light(Vector3(0, 4.5, 1), Color("ffe0b5"), 1.5, 10)
	overlay.anchors = {
		"kind": "room",
		"labels":
		[
			[
				table_pos + Vector3(.9, 1.24, .45),
				"table_top  /  y 1.12 m",
				Color("78e0c1"),
				Vector2(-500, 110)
			],
			[
				object_pos + Vector3(0, .72, 0),
				"Placed object",
				Color("f2bd72"),
				Vector2(-360, -110)
			],
			[
				Vector3(2.8, .04, 2.25),
				"floor_01  /  clear boundary",
				Color("78e0c1"),
				Vector2(-510, 75)
			],
			[Vector3(-3.85, 2.1, -2.5), "wall_north", Color("a9bdb8"), Vector2(60, -60)],
		],
	}


func _render() -> void:
	var args := OS.get_cmdline_user_args()
	for index in range(args.size() - 1):
		if args[index] == "--kind":
			kind = args[index + 1]
		if args[index] == "--output":
			output = args[index + 1]
	if kind not in ["menu", "place", "room"]:
		push_error("Unknown learning scene: " + kind)
		quit(2)
		return
	root.size = Vector2i(W, H)
	root.msaa_3d = Viewport.MSAA_8X
	root.use_debanding = true
	scene = Node3D.new()
	root.add_child(scene)
	Geometry.environment(scene)
	var layer := CanvasLayer.new()
	root.add_child(layer)
	overlay = SceneUI.new()
	overlay.layer_kind = "overlay"
	layer.add_child(overlay)
	if kind == "menu":
		_menu()
	elif kind == "place":
		_place()
	else:
		_room()
	for frame in range(5):
		await process_frame
	overlay.camera = camera
	overlay.queue_redraw()
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	var error := image.save_webp(output, .94)
	if error != OK:
		push_error("Could not save learning scene: %s" % error_string(error))
		quit(1)
		return
	print("LEARNING_SCENE=%s (%dx%d)" % [output, image.get_width(), image.get_height()])
	quit()
