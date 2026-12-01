class_name ApertureMesh
## A solid, bevelled arc in the XY plane. Four arcs form the open aperture.

static func create(start_angle: float, end_angle: float, outer: float, inner: float, depth: float, bevel: float) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := depth * 0.5
	var profile := PackedVector2Array([
		Vector2(inner + bevel, half), Vector2(outer - bevel, half),
		Vector2(outer, half - bevel), Vector2(outer, -half + bevel),
		Vector2(outer - bevel, -half), Vector2(inner + bevel, -half),
		Vector2(inner, -half + bevel), Vector2(inner, half - bevel),
	])
	var steps := 24
	for step in range(steps):
		var a := lerpf(start_angle, end_angle, float(step) / steps)
		var b := lerpf(start_angle, end_angle, float(step + 1) / steps)
		for edge in range(profile.size()):
			var next := (edge + 1) % profile.size()
			var p := _point(a, profile[edge])
			var q := _point(a, profile[next])
			var r := _point(b, profile[next])
			var s := _point(b, profile[edge])
			for vertex in [p, q, r, p, r, s]:
				tool.add_vertex(vertex)
	for angle in [start_angle, end_angle]:
		for edge in range(1, profile.size() - 1):
			for point in [profile[0], profile[edge], profile[edge + 1]]:
				tool.add_vertex(_point(angle, point))
	tool.generate_normals()
	return tool.commit()

static func crystal() -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var top := Vector3(0, 1.02, 0)
	var bottom := Vector3(0, -1.02, 0)
	var ring := [Vector3(.68, 0, 0), Vector3(0, 0, .48), Vector3(-.68, 0, 0), Vector3(0, 0, -.48)]
	for index in range(4):
		var next := (index + 1) % 4
		for vertex in [top, ring[next], ring[index], bottom, ring[index], ring[next]]:
			tool.add_vertex(vertex)
	tool.generate_normals()
	return tool.commit()

static func _point(angle: float, profile: Vector2) -> Vector3:
	return Vector3(cos(angle) * profile.x, sin(angle) * profile.x, profile.y)
