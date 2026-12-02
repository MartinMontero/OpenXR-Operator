extends GdUnitTestSuite

const Capture = preload("res://addons/magic_lantern/capture.gd")

var _capture: Node
var _old_use_xr := false


func before() -> void:
	_capture = Capture.new()
	get_tree().root.add_child(_capture)
	_old_use_xr = get_tree().root.use_xr


func after() -> void:
	get_tree().root.use_xr = _old_use_xr
	_capture.free()


func test_xr_root_uses_lazy_non_xr_mirror_with_synchronized_camera() -> void:
	var camera: XRCamera3D = auto_free(XRCamera3D.new())
	get_tree().root.add_child(camera)
	camera.global_position = Vector3(1, 2, 3)
	get_tree().root.use_xr = true
	_capture._prepare_capture_view()
	var mirror := _capture._mirror_vp as SubViewport
	assert_object(mirror).is_not_null()
	assert_str(str(mirror.name)).is_equal("_MagicLanternMirrorViewport")
	assert_bool(mirror.use_xr).is_false()
	assert_bool(mirror.world_3d == get_tree().root.world_3d).is_true()
	assert_vector(_capture._mirror_cam.global_position).is_equal(camera.global_position)
	assert_int(mirror.render_target_update_mode).is_equal(SubViewport.UPDATE_ONCE)


func test_single_color_verification_remains_strict() -> void:
	var image := Image.create(2, 2, false, Image.FORMAT_RGBA8)
	image.fill(Color.BLACK)
	assert_bool(_capture._is_single_colour(image)).is_true()
	image.set_pixel(1, 1, Color.WHITE)
	assert_bool(_capture._is_single_colour(image)).is_false()
