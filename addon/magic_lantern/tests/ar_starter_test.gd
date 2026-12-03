extends GdUnitTestSuite

const ARStarter = preload("res://addons/magic_lantern/ar_starter.gd")

var _fixture: Node3D
var _world: WorldEnvironment
var _starter: Node


func before() -> void:
	_fixture = Node3D.new()
	get_tree().root.add_child(_fixture)
	_world = WorldEnvironment.new()
	_world.name = "WorldEnvironment"
	_world.environment = Environment.new()
	_fixture.add_child(_world)
	_starter = ARStarter.new()
	_fixture.add_child(_starter)


func after() -> void:
	get_tree().root.transparent_bg = false
	_fixture.free()


func test_ar_mode_prefers_alpha_blend_when_available() -> void:
	var mode: int = (
		ARStarter
		. choose_ar_blend_mode(
			[
				XRInterface.XR_ENV_BLEND_MODE_OPAQUE,
				XRInterface.XR_ENV_BLEND_MODE_ADDITIVE,
				XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND,
			]
		)
	)
	assert_int(mode).is_equal(XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND)


func test_ar_mode_falls_back_to_additive_for_see_through_devices() -> void:
	var mode: int = ARStarter.choose_ar_blend_mode(
		[XRInterface.XR_ENV_BLEND_MODE_OPAQUE, XRInterface.XR_ENV_BLEND_MODE_ADDITIVE]
	)
	assert_int(mode).is_equal(XRInterface.XR_ENV_BLEND_MODE_ADDITIVE)


func test_ar_mode_rejects_opaque_only_runtimes() -> void:
	var mode: int = ARStarter.choose_ar_blend_mode([XRInterface.XR_ENV_BLEND_MODE_OPAQUE])
	assert_int(mode).is_equal(-1)


func test_switch_to_ar_fails_closed_without_an_initialized_xr_runtime() -> void:
	assert_bool(_starter.switch_to_ar()).is_false()
	assert_str(_starter.last_error).contains("not initialized")
	var status: Dictionary = _starter.get_ar_status()
	assert_bool(status["ar_supported"]).is_false()
	assert_bool(status["ar_blend_active"]).is_false()
	assert_str(status["current_blend_mode"]).is_equal("NONE")


func test_alpha_ar_configures_a_transparent_background_and_ambient_color() -> void:
	assert_object(_starter._world_environment()).is_same(_world)
	assert_object(_world.environment).is_not_null()
	assert_bool(_starter._has_environment()).is_true()
	_starter._apply_ar_environment(XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND)
	assert_bool(get_tree().root.transparent_bg).is_true()
	assert_int(_world.environment.background_mode).is_equal(Environment.BG_COLOR)
	assert_bool(_world.environment.background_color.is_equal_approx(Color(0, 0, 0, 0))).is_true()
	assert_int(_world.environment.ambient_light_source).is_equal(Environment.AMBIENT_SOURCE_COLOR)


func test_additive_ar_uses_a_nontransparent_black_viewport_background() -> void:
	_starter._apply_ar_environment(XRInterface.XR_ENV_BLEND_MODE_ADDITIVE)
	assert_bool(get_tree().root.transparent_bg).is_false()
	assert_int(_world.environment.background_mode).is_equal(Environment.BG_COLOR)
	assert_bool(_world.environment.background_color.is_equal_approx(Color(0, 0, 0, 0))).is_true()
	assert_int(_world.environment.ambient_light_source).is_equal(Environment.AMBIENT_SOURCE_COLOR)


func test_vr_configuration_restores_an_opaque_sky_background() -> void:
	_starter._apply_ar_environment(XRInterface.XR_ENV_BLEND_MODE_ALPHA_BLEND)
	_starter._apply_vr_environment()
	assert_bool(get_tree().root.transparent_bg).is_false()
	assert_int(_world.environment.background_mode).is_equal(Environment.BG_SKY)
	assert_int(_world.environment.ambient_light_source).is_equal(Environment.AMBIENT_SOURCE_BG)
