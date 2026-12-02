extends Control
## Crisp, task-specific interface and evidence overlays for the learning renders.

var layer_kind := "overlay"
var camera: Camera3D
var anchors: Dictionary = {}
var ink := Color("f4f1e9")
var muted := Color("a9bdb8")
var teal := Color("78e0c1")
var amber := Color("f2bd72")
var glass := Color(0.035, 0.075, 0.085, 0.94)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _box(
	rect: Rect2, color: Color, radius: int = 24, border: Color = Color.TRANSPARENT, width: int = 0
) -> void:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.corner_radius_top_left = radius
	style.corner_radius_top_right = radius
	style.corner_radius_bottom_left = radius
	style.corner_radius_bottom_right = radius
	style.border_color = border
	style.set_border_width_all(width)
	draw_style_box(style, rect)


func _text(value: String, pos: Vector2, font_size: int = 32, color: Color = Color.WHITE) -> void:
	draw_string(ThemeDB.fallback_font, pos, value, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)


func _chip(value: String, rect: Rect2, color: Color) -> void:
	_box(rect, Color(color, .12), 18, Color(color, .5), 2)
	_text(value, rect.position + Vector2(20, rect.size.y * .5 + 10), 24, color)


func _check(pos: Vector2, color: Color) -> void:
	draw_circle(pos, 23, Color(color, .18))
	draw_polyline(
		PackedVector2Array([pos + Vector2(-11, 0), pos + Vector2(-2, 9), pos + Vector2(13, -10)]),
		color,
		4,
		true
	)


func _arrow(a: Vector2, b: Vector2, color: Color) -> void:
	draw_line(a, b, color, 3, true)
	var direction := (b - a).normalized()
	var side := direction.orthogonal()
	draw_colored_polygon(
		PackedVector2Array([b, b - direction * 18 + side * 9, b - direction * 18 - side * 9]), color
	)


func _draw() -> void:
	if layer_kind != "overlay":
		_draw_screen()
		return
	_draw_header()
	match layer_kind:
		"overlay":
			pass
		_:
			pass
	if anchors.get("kind", "menu") == "menu":
		_menu_evidence()
		_footer(
			[
				"OBSERVE  Settings + Comfort",
				"ACT  Aim + primary input",
				"VERIFY  ON + fresh capture"
			]
		)
	elif anchors.get("kind") == "place":
		_place_evidence()
		_footer(
			[
				"OBSERVE  Target + controller pose",
				"ACT  Smooth move + press",
				"VERIFY  Pressed + visual state"
			]
		)
	else:
		_room_evidence()
		_footer(
			[
				"OBSERVE  Surfaces + semantics",
				"DECIDE  Choose table_top",
				"VERIFY  Contact + capture"
			]
		)
	_draw_anchors()


func _draw_header() -> void:
	var kind: String = anchors.get("kind", "menu")
	var title := "MENU CHECK"
	var subtitle := "Settings / Comfort mode"
	if kind == "place":
		title = "PLACE & PRESS"
		subtitle = "Spatial button / primary input"
	elif kind == "room":
		title = "ROOM SCAN"
		subtitle = "Semantic surfaces / intended placement"
	_box(Rect2(54, 48, 860, 130), Color(0.025, 0.055, 0.065, .86), 26, Color(1, 1, 1, .12), 2)
	_text(title, Vector2(88, 105), 38, amber)
	_text(subtitle, Vector2(88, 151), 28, ink)
	_chip("LEARNING SIMULATION  /  NO DEVICE INPUT", Rect2(1720, 60, 620, 62), teal)


func _footer(steps: Array) -> void:
	_box(Rect2(54, 1160, 2292, 132), Color(0.02, 0.045, 0.052, .94), 24, Color(1, 1, 1, .11), 2)
	for index in range(steps.size()):
		var x := 92.0 + index * 748.0
		_text("0%d" % (index + 1), Vector2(x, 1239), 30, amber)
		_text(steps[index], Vector2(x + 64, 1239), 27, ink)
		if index < 2:
			_arrow(Vector2(x + 630, 1224), Vector2(x + 700, 1224), Color(teal, .65))


func _menu_evidence() -> void:
	_box(Rect2(1740, 210, 600, 480), glass, 28, Color(teal, .35), 2)
	_text("EXPECTED EVIDENCE", Vector2(1784, 268), 25, teal)
	_text("One control. One visible change.", Vector2(1784, 316), 30, ink)
	_box(Rect2(1780, 356, 520, 96), Color(1, 1, 1, .055), 16)
	_text("BEFORE", Vector2(1806, 393), 22, muted)
	_text("Comfort mode     OFF", Vector2(1806, 431), 30, ink)
	_arrow(Vector2(2040, 472), Vector2(2040, 508), amber)
	_box(Rect2(1780, 524, 520, 106), Color(teal, .10), 16, Color(teal, .45), 2)
	_check(Vector2(1820, 577), teal)
	_text("AFTER", Vector2(1862, 561), 22, teal)
	_text("Comfort mode     ON", Vector2(1862, 607), 32, ink)
	_text("Read state + compare capture_01 / capture_02", Vector2(1784, 668), 21, muted)


func _place_evidence() -> void:
	_box(Rect2(1730, 208, 610, 526), glass, 28, Color(amber, .38), 2)
	_text("CAUSE → EFFECT", Vector2(1774, 266), 25, amber)
	_text("Same target. Measured approach.", Vector2(1774, 313), 29, ink)
	_box(Rect2(1770, 350, 530, 118), Color(1, 1, 1, .055), 16)
	_text("01  SMOOTH POSE", Vector2(1796, 389), 22, muted)
	_text("12 samples  /  0.60 s", Vector2(1796, 437), 33, ink)
	_box(Rect2(1770, 488, 530, 100), Color(1, 1, 1, .055), 16)
	_text("02  PRIMARY INPUT", Vector2(1796, 529), 22, muted)
	_text("pressed: false → true", Vector2(1796, 570), 30, ink)
	_box(Rect2(1770, 608, 530, 88), Color(teal, .1), 16)
	_check(Vector2(1810, 652), teal)
	_text("RESULT  button.pressed = true", Vector2(1852, 660), 26, ink)
	_text("Confirm the target did not move.", Vector2(1774, 716), 21, muted)


func _room_evidence() -> void:
	_box(Rect2(1740, 206, 600, 602), glass, 28, Color(teal, .36), 2)
	_text("SURFACE INSPECTION", Vector2(1784, 264), 25, teal)
	_text("Choose a surface, not empty space.", Vector2(1784, 311), 28, ink)
	var rows := [["floor_01", "FLOOR"], ["wall_north", "WALL"], ["table_top", "TABLE"]]
	for index in range(rows.size()):
		var y := 352.0 + index * 78
		var selected: bool = index == 2
		_box(
			Rect2(1780, y, 520, 62),
			Color(teal, .13) if selected else Color(1, 1, 1, .045),
			12,
			Color(teal, .5) if selected else Color.TRANSPARENT,
			2
		)
		_text(rows[index][0], Vector2(1804, y + 41), 27, teal if selected else ink)
		_text(rows[index][1], Vector2(2150, y + 40), 20, muted)
	_box(Rect2(1780, 606, 520, 154), Color(teal, .09), 16)
	_check(Vector2(1820, 649), teal)
	_text("SURFACE CONTACT", Vector2(1862, 654), 24, teal)
	_text("table_y       1.12 m", Vector2(1810, 702), 25, ink)
	_text("object_bottom 1.12 m", Vector2(1810, 740), 25, ink)
	_text("Verify in a capture; check the real room too.", Vector2(1784, 790), 20, muted)


func _draw_anchors() -> void:
	if camera == null:
		return
	for item in anchors.get("labels", []):
		var screen := camera.unproject_position(item[0])
		var label: String = item[1]
		var color: Color = item[2]
		var offset: Vector2 = item[3]
		var end := screen + offset
		draw_circle(screen, 8, color)
		draw_circle(screen, 18, Color(color, .22))
		draw_line(screen + Vector2(18, 0), end, Color(color, .8), 2, true)
		_box(
			Rect2(end - Vector2(8, 34), Vector2(34 + label.length() * 16, 54)),
			Color(0.025, 0.055, 0.065, .9),
			12,
			Color(color, .45),
			2
		)
		_text(label, end + Vector2(8, 3), 24, color)


func _draw_screen() -> void:
	var screen_kind: String = anchors.get("kind", "menu")
	_box(Rect2(Vector2.ZERO, size), Color("101e24"), 42)
	if screen_kind == "place":
		_draw_place_screen()
	else:
		_draw_menu_screen()


func _draw_menu_screen() -> void:
	_box(Rect2(0, 0, 320, size.y), Color("132a30"), 42)
	_text("SETTINGS", Vector2(56, 88), 26, teal)
	_text("Preferences", Vector2(56, 154), 38, ink)
	var nav := ["General", "Video", "Audio", "Comfort"]
	for index in range(nav.size()):
		var y := 244.0 + index * 104
		if index == 3:
			_box(Rect2(32, y - 52, 256, 82), Color(teal, .16), 16, Color(teal, .5), 2)
		_text(nav[index], Vector2(70, y), 32, teal if index == 3 else muted)
	_text("MAGIC LANTERN  /  LOCAL", Vector2(52, 900), 19, muted)
	_text("Comfort", Vector2(390, 118), 54, ink)
	_text("Make movement feel right for you.", Vector2(390, 170), 26, muted)
	_box(Rect2(382, 224, 944, 2), Color(1, 1, 1, .1))
	_text("DISPLAY", Vector2(390, 292), 22, muted)
	_box(Rect2(374, 344, 956, 176), Color(teal, .12), 24, teal, 4)
	_text("Comfort mode", Vector2(410, 424), 43, ink)
	_text("Reduce camera motion and use a stable vignette", Vector2(410, 474), 25, muted)
	_box(Rect2(1136, 393, 142, 66), teal, 33)
	draw_circle(Vector2(1240, 426), 25, Color("f8fffc"))
	_text("ON", Vector2(1060, 438), 25, teal)
	_box(Rect2(382, 566, 944, 2), Color(1, 1, 1, .1))
	_text("Turning", Vector2(410, 656), 34, ink)
	_text("Snap", Vector2(1150, 656), 30, muted)
	_text("Vignette strength", Vector2(410, 766), 34, ink)
	_text("Medium", Vector2(1112, 766), 30, muted)
	_box(Rect2(388, 836, 924, 66), Color(1, 1, 1, .04), 14)
	_text("Change applied locally · capture pending", Vector2(420, 879), 23, amber)


func _draw_place_screen() -> void:
	_text("SPATIAL CONTROL", Vector2(74, 96), 26, teal)
	_text("Chapter controls", Vector2(74, 172), 52, ink)
	_text("Target: ui/chapter_play", Vector2(74, 226), 25, muted)
	_box(Rect2(72, 286, size.x - 144, 286), Color("18383b"), 30, Color(teal, .45), 3)
	_box(Rect2(112, 332, size.x - 224, 126), teal, 24)
	_text("PLAY CHAPTER", Vector2(220, 413), 48, Color("092c2a"))
	_text("PRESSED  /  PRIMARY INPUT", Vector2(242, 520), 28, teal)
	_text("Controller aligned", Vector2(84, 672), 34, ink)
	_check(Vector2(122, 738), teal)
	_text("Pose reached", Vector2(172, 750), 30, ink)
	_check(Vector2(530, 738), teal)
	_text("Input sent", Vector2(580, 750), 30, ink)
	_box(Rect2(74, 828, size.x - 148, 72), Color(amber, .09), 14)
	_text("Verify state + capture before continuing", Vector2(108, 876), 25, amber)
