class_name LanternMesh
## Smooth, bevelled housing geometry for the reproducible Magic Lantern mark.

static func rounded_box(size: Vector3, radius: float, bevel: float) -> ArrayMesh:
	var profiles: Array[Vector4] = [
		Vector4(size.x - bevel * 2.0, size.y - bevel * 2.0, radius - bevel, -size.z * 0.5),
		Vector4(size.x, size.y, radius, -size.z * 0.5 + bevel),
		Vector4(size.x, size.y, radius, size.z * 0.5 - bevel),
		Vector4(size.x - bevel * 2.0, size.y - bevel * 2.0, radius - bevel, size.z * 0.5),
	]
	var sides := SurfaceTool.new()
	sides.begin(Mesh.PRIMITIVE_TRIANGLES)
	for ring in range(profiles.size() - 1):
		var a := _rounded_rectangle(profiles[ring])
		var b := _rounded_rectangle(profiles[ring + 1])
		for index in range(a.size()):
			var next := (index + 1) % a.size()
			for vertex in [a[index], b[index], b[next], a[index], b[next], a[next]]:
				sides.add_vertex(vertex)
	sides.index()
	sides.generate_normals()
	var mesh := sides.commit()

	var caps := SurfaceTool.new()
	caps.begin(Mesh.PRIMITIVE_TRIANGLES)
	for profile in [profiles[0], profiles[profiles.size() - 1]]:
		var points := _rounded_rectangle(profile)
		var center := Vector3(0, 0, profile.w)
		for index in range(points.size()):
			var next := (index + 1) % points.size()
			if profile.w < 0:
				for vertex in [center, points[index], points[next]]:
					caps.add_vertex(vertex)
			else:
				for vertex in [center, points[next], points[index]]:
					caps.add_vertex(vertex)
	caps.generate_normals()
	caps.commit(mesh)
	return mesh

static func _rounded_rectangle(profile: Vector4) -> PackedVector3Array:
	var points := PackedVector3Array()
	var half_width := profile.x * 0.5
	var half_height := profile.y * 0.5
	var radius := profile.z
	var centers := [
		Vector2(half_width - radius, half_height - radius),
		Vector2(-half_width + radius, half_height - radius),
		Vector2(-half_width + radius, -half_height + radius),
		Vector2(half_width - radius, -half_height + radius),
	]
	var steps := 20
	for corner in range(4):
		for step in range(steps + 1):
			var angle := deg_to_rad((corner * 90.0) + (float(step) / steps * 90.0))
			var point: Vector2 = centers[corner] + Vector2(cos(angle), sin(angle)) * radius
			points.append(Vector3(point.x, point.y, profile.w))
	return points
