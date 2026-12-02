class_name LearningGeometry
## Procedural PBR set dressing and recognizable motion-controller geometry.


static func material(
	color: Color, metallic: float = 0.0, roughness: float = 0.5, emission: float = 0.0
) -> StandardMaterial3D:
	var result := StandardMaterial3D.new()
	result.albedo_color = color
	result.metallic = metallic
	result.roughness = roughness
	if emission > 0:
		result.emission_enabled = true
		result.emission = color
		result.emission_energy_multiplier = emission
	return result


static func mesh(
	parent: Node3D, geometry: Mesh, mat: Material, pos: Vector3 = Vector3.ZERO
) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = geometry
	node.material_override = mat
	node.position = pos
	parent.add_child(node)
	return node


static func box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var geometry := BoxMesh.new()
	geometry.size = size
	return mesh(parent, geometry, mat, pos)


static func cylinder(
	parent: Node3D, radius: float, depth: float, pos: Vector3, mat: Material, segments: int = 64
) -> MeshInstance3D:
	var geometry := CylinderMesh.new()
	geometry.top_radius = radius
	geometry.bottom_radius = radius
	geometry.height = depth
	geometry.radial_segments = segments
	geometry.rings = 3
	return mesh(parent, geometry, mat, pos)


static func sphere(parent: Node3D, radius: float, pos: Vector3, mat: Material) -> MeshInstance3D:
	var geometry := SphereMesh.new()
	geometry.radius = radius
	geometry.height = radius * 2
	geometry.radial_segments = 64
	geometry.rings = 32
	return mesh(parent, geometry, mat, pos)


static func torus(
	parent: Node3D, radius: float, thickness: float, pos: Vector3, mat: Material
) -> MeshInstance3D:
	var geometry := TorusMesh.new()
	geometry.inner_radius = radius - thickness
	geometry.outer_radius = radius + thickness
	geometry.rings = 96
	geometry.ring_segments = 20
	return mesh(parent, geometry, mat, pos)


static func beam(
	parent: Node3D, a: Vector3, b: Vector3, radius: float, mat: Material
) -> MeshInstance3D:
	var delta := b - a
	var node := cylinder(parent, radius, delta.length(), (a + b) * .5, mat, 24)
	node.quaternion = Quaternion(Vector3.UP, delta.normalized())
	return node


static func dotted_path(
	parent: Node3D, a: Vector3, b: Vector3, mat: Material, count: int = 14
) -> void:
	for index in range(count):
		var t := float(index) / float(count - 1)
		var point := a.lerp(b, t) + Vector3(0, sin(t * PI) * .24, 0)
		sphere(parent, .025 + t * .01, point, mat)


static func controller(
	parent: Node3D, pos: Vector3, rotation: Vector3, scale_factor: float = 1.0
) -> Node3D:
	var rig := Node3D.new()
	rig.position = pos
	rig.rotation_degrees = rotation
	rig.scale = Vector3.ONE * scale_factor
	parent.add_child(rig)
	var shell := material(Color("b9c5c4"), .08, .34)
	var edge := material(Color("aababc"), .38, .3)
	var dark := material(Color("142327"), .15, .32)
	var rubber := material(Color("26373b"), .02, .68)
	var glow := material(Color("75e2c3"), .15, .24, .8)
	var ring := torus(rig, .47, .065, Vector3(0, .28, 0), shell)
	ring.rotation_degrees.x = 90
	var inner_light := torus(rig, .465, .012, Vector3(0, .28, .058), glow)
	inner_light.rotation_degrees.x = 90
	var top := cylinder(rig, .29, .13, Vector3(0, -.04, .005), shell)
	top.rotation_degrees.x = 90
	var grip := mesh(rig, CapsuleMesh.new(), shell, Vector3(0, -.43, -.02))
	grip.scale = Vector3(.48, .82, .42)
	grip.rotation_degrees.z = -10
	var side := mesh(rig, CapsuleMesh.new(), rubber, Vector3(.035, -.45, .15))
	side.scale = Vector3(.30, .64, .12)
	side.rotation_degrees.z = -10
	var stick_base := cylinder(rig, .10, .036, Vector3(-.075, .01, .092), edge, 48)
	stick_base.rotation_degrees.x = 90
	var stick := cylinder(rig, .066, .07, Vector3(-.075, .01, .13), dark, 48)
	stick.rotation_degrees.x = 90
	for button_pos in [Vector3(.105, .06, .105), Vector3(.15, -.04, .105)]:
		var button := cylinder(rig, .042, .026, button_pos, dark, 40)
		button.rotation_degrees.x = 90
	var trigger := box(rig, Vector3(.15, .22, .07), Vector3(0, -.17, -.19), dark)
	trigger.rotation_degrees.x = -18
	for index in range(10):
		var angle := TAU * float(index) / 10.0
		sphere(rig, .018, Vector3(cos(angle) * .47, .28 + sin(angle) * .47, .064), dark)
	var strap := torus(rig, .24, .012, Vector3(-.12, -.88, -.02), rubber)
	strap.scale = Vector3(.65, 1.4, 1)
	strap.rotation_degrees = Vector3(72, 12, -18)
	return rig


static func light(parent: Node3D, rotation: Vector3, color: Color, energy: float) -> void:
	var lamp := DirectionalLight3D.new()
	lamp.rotation_degrees = rotation
	lamp.light_color = color
	lamp.light_energy = energy
	lamp.shadow_enabled = true
	parent.add_child(lamp)


static func environment(parent: Node3D) -> void:
	var world := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("081217")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("b6cbd0")
	env.ambient_light_energy = .42
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.0
	world.environment = env
	parent.add_child(world)
	light(parent, Vector3(-38, -32, -12), Color("ffe0b5"), .95)
	light(parent, Vector3(-24, 145, 18), Color("8bded3"), .58)


static func room_shell(parent: Node3D, width: float = 10.0, depth: float = 8.0) -> void:
	var floor_mat := material(Color("26393d"), .05, .72)
	var wall_mat := material(Color("1b3035"), .02, .82)
	var trim := material(Color("456064"), .15, .48)
	box(parent, Vector3(width, .12, depth), Vector3(0, -.08, 0), floor_mat)
	box(parent, Vector3(width, 5.5, .15), Vector3(0, 2.7, -depth * .5), wall_mat)
	box(parent, Vector3(.15, 5.5, depth), Vector3(-width * .5, 2.7, 0), wall_mat)
	box(parent, Vector3(width, .1, .12), Vector3(0, .08, -depth * .5 + .1), trim)
	box(parent, Vector3(.12, .1, depth), Vector3(-width * .5 + .1, .08, 0), trim)
	for index in range(9):
		box(
			parent,
			Vector3(.012, .006, depth - .3),
			Vector3(-4 + index, .001, 0),
			material(Color("31494d"), 0, .8)
		)


static func screen(
	parent: Node3D, kind: String, pos: Vector3, dimensions: Vector2, ui_script: GDScript
) -> MeshInstance3D:
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1400, 960)
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.transparent_bg = false
	parent.add_child(viewport)
	var canvas: Control = ui_script.new()
	canvas.layer_kind = "screen"
	canvas.anchors = {"kind": kind}
	canvas.size = Vector2(1400, 960)
	viewport.add_child(canvas)
	var frame := box(
		parent,
		Vector3(dimensions.x + .16, dimensions.y + .16, .12),
		pos,
		material(Color("819391"), .58, .24)
	)
	var quad := QuadMesh.new()
	quad.size = dimensions
	var mat := material(Color.WHITE, 0, .45)
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_texture = viewport.get_texture()
	var display := mesh(parent, quad, mat, pos + Vector3(0, 0, .067))
	frame.name = "DisplayFrame"
	return display


static func table(parent: Node3D, pos: Vector3) -> void:
	var wood := material(Color("745d45"), .05, .48)
	var metal := material(Color("24383b"), .62, .3)
	box(parent, Vector3(2.8, .16, 1.45), pos + Vector3(0, 1.04, 0), wood)
	for x in [-1.18, 1.18]:
		for z in [-.52, .52]:
			box(parent, Vector3(.10, 1.0, .10), pos + Vector3(x, .50, z), metal)


static func placement_object(parent: Node3D, pos: Vector3) -> void:
	var metal := material(Color("b58a4c"), .75, .27)
	var dark := material(Color("183b39"), .35, .32)
	var glow := material(Color("f2ad53"), .18, .2, 1.4)
	cylinder(parent, .28, .09, pos + Vector3(0, .045, 0), metal)
	cylinder(parent, .24, .52, pos + Vector3(0, .34, 0), dark)
	sphere(parent, .18, pos + Vector3(0, .37, .19), glow)
	cylinder(parent, .29, .08, pos + Vector3(0, .64, 0), metal)
	var handle := torus(parent, .21, .022, pos + Vector3(0, .78, 0), metal)
	handle.rotation_degrees.x = 90


static func outline(parent: Node3D, center: Vector3, extents: Vector3, mat: Material) -> void:
	for y in [-1, 1]:
		for z in [-1, 1]:
			beam(
				parent,
				center + Vector3(-extents.x, y * extents.y, z * extents.z),
				center + Vector3(extents.x, y * extents.y, z * extents.z),
				.012,
				mat
			)
		for x in [-1, 1]:
			beam(
				parent,
				center + Vector3(x * extents.x, y * extents.y, -extents.z),
				center + Vector3(x * extents.x, y * extents.y, extents.z),
				.012,
				mat
			)
	for x in [-1, 1]:
		for z in [-1, 1]:
			beam(
				parent,
				center + Vector3(x * extents.x, -extents.y, z * extents.z),
				center + Vector3(x * extents.x, extents.y, z * extents.z),
				.012,
				mat
			)
