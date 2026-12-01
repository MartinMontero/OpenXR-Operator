extends SceneTree
## Magic Lantern's abstract light aperture. No literal lantern or wing geometry.
const Aperture = preload("res://aperture_mesh.gd")
var gold: StandardMaterial3D
var metal: StandardMaterial3D
var teal: StandardMaterial3D
var light_mat: StandardMaterial3D

func _initialize() -> void:
	call_deferred("_render")

func _material(color: Color, metallic: float, roughness: float, emission: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = metallic
	m.roughness = roughness
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if emission > 0:
		m.emission_enabled = true
		m.emission = color
		m.emission_energy_multiplier = emission
	return m

func _add_mesh(parent: Node3D, geometry: Mesh, material: Material, pos: Vector3 = Vector3.ZERO) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = geometry
	node.material_override = material
	node.position = pos
	parent.add_child(node)
	return node

func _torus(parent: Node3D, radius: float, thickness: float, material: Material) -> MeshInstance3D:
	var geometry := TorusMesh.new()
	geometry.inner_radius = radius - thickness
	geometry.outer_radius = radius + thickness
	geometry.rings = 128
	geometry.ring_segments = 12
	return _add_mesh(parent, geometry, material)

func _glow(parent: Node3D) -> void:
	var gradient := Gradient.new()
	gradient.offsets = PackedFloat32Array([0.0, 0.2, 0.55, 1.0])
	gradient.colors = PackedColorArray([Color(1, .7, .2, .45), Color(1, .4, .08, .2), Color(.9, .16, .02, .05), Color(0, 0, 0, 0)])
	var texture := GradientTexture2D.new()
	texture.gradient = gradient
	texture.width = 256
	texture.height = 256
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(.5, .5)
	texture.fill_to = Vector2(1, .5)
	var sprite := Sprite3D.new()
	sprite.texture = texture
	sprite.pixel_size = .018
	sprite.position.z = -.5
	sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	parent.add_child(sprite)

func _aperture(parent: Node3D) -> void:
	# Four independent machined arcs leave deliberate negative space at the axes.
	for index in range(4):
		var start := index * PI * .5 + deg_to_rad(8)
		var end := (index + 1) * PI * .5 - deg_to_rad(8)
		_add_mesh(parent, Aperture.create(start, end, 2.05, 1.52, .38, .09), metal)
		_add_mesh(parent, Aperture.create(start, end, 1.59, 1.50, .075, .025), gold, Vector3(0, 0, .22))
		_add_mesh(parent, Aperture.create(start, end, 2.065, 2.0, .065, .02), gold, Vector3(0, 0, -.20))

func _core(parent: Node3D) -> void:
	var core := _add_mesh(parent, Aperture.crystal(), light_mat, Vector3(0, 0, .12))
	core.rotation.z = -.12

	var orbit := _torus(parent, 1.17, .025, gold)
	orbit.rotation = Vector3(PI / 2 + .32, .18, -.18)
	var satellite_geometry := SphereMesh.new()
	satellite_geometry.radius = .10
	satellite_geometry.height = .20
	var satellite := _add_mesh(orbit, satellite_geometry, teal, Vector3(1.17, 0, 0))
	satellite.material_override = teal

	var inner := _torus(parent, .93, .018, gold)
	inner.rotation = Vector3(PI / 2 - .20, -.28, .28)
	_glow(parent)
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0, 0, 1.4)
	lamp.light_color = Color("ffad42")
	lamp.light_energy = 3.0
	lamp.omni_range = 4.0
	parent.add_child(lamp)

func _light(parent: Node3D, rotation: Vector3, color: Color, energy: float) -> void:
	var lamp := DirectionalLight3D.new()
	lamp.rotation_degrees = rotation
	lamp.light_color = color
	lamp.light_energy = energy
	parent.add_child(lamp)

func _render() -> void:
	var args := OS.get_cmdline_user_args()
	var output := "res://magic-lantern-3d.png"
	for index in range(args.size() - 1):
		if args[index] == "--output":
			output = args[index + 1]
	root.transparent_bg = true
	root.size = Vector2i(1600, 1200)
	root.msaa_3d = Viewport.MSAA_8X
	root.use_debanding = true
	gold = _material(Color("d8aa58"), .82, .22)
	metal = _material(Color("181923"), .78, .26)
	teal = _material(Color("29c5b5"), .48, .18, .35)
	light_mat = _material(Color("e88b24"), .28, .16, .38)

	var scene := Node3D.new()
	root.add_child(scene)
	var world := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0, 0, 0, 0)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("c5d4ed")
	environment.ambient_light_energy = .45
	environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	world.environment = environment
	scene.add_child(world)

	var mark := Node3D.new()
	mark.rotation.z = -.12
	scene.add_child(mark)
	_aperture(mark)
	_core(mark)
	_light(scene, Vector3(-30, -35, -10), Color("ffe2ad"), 1.8)
	_light(scene, Vector3(-15, 145, 20), Color("66d8d0"), 1.25)
	_light(scene, Vector3(-65, 25, 0), Color("8eaaff"), .65)

	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 5.65
	camera.position = Vector3(4.0, 3.2, 13.0)
	scene.add_child(camera)
	camera.look_at(Vector3.ZERO, Vector3.UP)
	camera.current = true

	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	var error := image.save_png(output)
	if error == OK:
		error = image.save_webp(output.get_basename() + ".webp", .92)
	if error != OK:
		push_error("Could not save logo: %s" % error_string(error))
		quit(1)
		return
	print("MAGIC_LANTERN_APERTURE=%s (%dx%d)" % [output, image.get_width(), image.get_height()])
	quit()
