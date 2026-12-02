extends SceneTree
## Magic Lantern's minimal enamel-and-brass optical instrument.
const Lantern = preload("res://lantern_mesh.gd")

var enamel: StandardMaterial3D
var dark_metal: StandardMaterial3D
var brass: StandardMaterial3D
var optical_glass: StandardMaterial3D

func _initialize() -> void:
	call_deferred("_render")

func _material(color: Color, metallic: float, roughness: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.metallic = metallic
	material.roughness = roughness
	return material

func _add_mesh(parent: Node3D, geometry: Mesh, material: Material, pos: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = geometry
	node.material_override = material
	node.position = pos
	parent.add_child(node)
	return node

func _cylinder(parent: Node3D, radius: float, depth: float, pos: Vector3, material: Material) -> MeshInstance3D:
	var geometry := CylinderMesh.new()
	geometry.top_radius = radius
	geometry.bottom_radius = radius
	geometry.height = depth
	geometry.radial_segments = 128
	geometry.rings = 4
	var node := _add_mesh(parent, geometry, material, pos)
	node.rotation_degrees.x = 90
	return node

func _ring(parent: Node3D, radius: float, thickness: float, pos: Vector3, material: Material) -> MeshInstance3D:
	var geometry := TorusMesh.new()
	geometry.inner_radius = radius - thickness
	geometry.outer_radius = radius + thickness
	geometry.rings = 128
	geometry.ring_segments = 20
	var node := _add_mesh(parent, geometry, material, pos)
	node.rotation_degrees.x = 90
	return node

func _light(parent: Node3D, rotation: Vector3, color: Color, energy: float) -> void:
	var lamp := DirectionalLight3D.new()
	lamp.rotation_degrees = rotation
	lamp.light_color = color
	lamp.light_energy = energy
	parent.add_child(lamp)

func _instrument(parent: Node3D) -> void:
	# One restrained housing, one optical assembly, one handle. No ornamental clutter.
	_add_mesh(parent, Lantern.rounded_box(Vector3(2.65, 2.72, 1.18), .31, .075), enamel)

	_ring(parent, .70, .05, Vector3(0, 1.33, -.28), dark_metal)
	_cylinder(parent, 1.005, .16, Vector3(0, .02, .72), brass)
	_cylinder(parent, .935, .43, Vector3(0, .02, .91), dark_metal)
	_ring(parent, .925, .035, Vector3(0, .02, .82), brass)
	_cylinder(parent, .93, .075, Vector3(0, .02, 1.145), brass)
	_cylinder(parent, .81, .045, Vector3(0, .02, 1.19), dark_metal)
	_ring(parent, .805, .04, Vector3(0, .02, 1.225), brass)

	var lens_geometry := SphereMesh.new()
	lens_geometry.radius = .755
	lens_geometry.height = 1.51
	lens_geometry.radial_segments = 128
	lens_geometry.rings = 64
	var lens := _add_mesh(parent, lens_geometry, optical_glass, Vector3(0, .02, 1.21))
	lens.scale.z = .19

	var lamp := OmniLight3D.new()
	lamp.position = Vector3(-.3, .45, 2.3)
	lamp.light_color = Color("ffd49a")
	lamp.light_energy = .35
	lamp.omni_range = 5.0
	parent.add_child(lamp)

func _render() -> void:
	var args := OS.get_cmdline_user_args()
	var output := "res://magic-lantern-3d.png"
	for index in range(args.size() - 1):
		if args[index] == "--output":
			output = args[index + 1]
	root.transparent_bg = true
	root.size = Vector2i(1600, 1600)
	root.msaa_3d = Viewport.MSAA_8X
	root.use_debanding = true

	enamel = _material(Color("173b37"), .38, .34)
	dark_metal = _material(Color("151f22"), .72, .29)
	brass = _material(Color("bd9558"), .84, .30)
	optical_glass = _material(Color("a95622"), .38, .15)
	optical_glass.emission_enabled = true
	optical_glass.emission = Color("d77a20")
	optical_glass.emission_energy_multiplier = .22
	optical_glass.clearcoat_enabled = true
	optical_glass.clearcoat = 1.0
	optical_glass.clearcoat_roughness = .08

	var scene := Node3D.new()
	root.add_child(scene)
	var world := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0, 0, 0, 0)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("cad9df")
	environment.ambient_light_energy = .38
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var sky := Sky.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color("26444b")
	sky_material.sky_horizon_color = Color("e3c8a2")
	sky_material.ground_bottom_color = Color("10171c")
	sky_material.ground_horizon_color = Color("8a8275")
	sky.sky_material = sky_material
	environment.sky = sky
	world.environment = environment
	scene.add_child(world)

	var instrument := Node3D.new()
	scene.add_child(instrument)
	_instrument(instrument)
	_light(scene, Vector3(-32, -38, -8), Color("ffe1b0"), 1.3)
	_light(scene, Vector3(-18, 142, 12), Color("82d9d0"), .7)
	_light(scene, Vector3(-62, 34, -12), Color("d4e1ff"), .65)

	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 5.1
	camera.position = Vector3(3.8, 2.2, 10.0)
	scene.add_child(camera)
	camera.look_at(Vector3(0, .2, .15), Vector3.UP)
	camera.current = true

	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	var error := image.save_png(output)
	if error == OK:
		error = image.save_webp(output.get_basename() + ".webp", .94)
	if error != OK:
		push_error("Could not save logo: %s" % error_string(error))
		quit(1)
		return
	print("MAGIC_LANTERN_INSTRUMENT=%s (%dx%d)" % [output, image.get_width(), image.get_height()])
	quit()
