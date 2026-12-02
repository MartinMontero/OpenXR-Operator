# Field Guide learning scenes

These original Godot 4.7.1 scenes generate the three **2400 × 1350 WebP** images used by the Field Guide's Menu check, Place & press, and Room scan tabs. They are task-specific instructional renders, not stock photography or decorative controller close-ups.

- **Menu check:** a Settings panel, a controller ray on the Comfort toggle, and OFF → ON evidence with before/after captures.
- **Place & press:** distinct start/end controller poses, a dotted smooth-approach path, primary input on a named spatial button, and pressed-state evidence.
- **Room scan:** labeled floor, wall, and tabletop surfaces; a clear boundary; a bounded object on the table; and matching 1.12 m contact heights.

`learning_geometry.gd` builds the room, PBR materials, controllers, target rays, and furniture procedurally. `scene_ui.gd` draws the embedded interfaces and evidence overlays. `render_scenes.gd` selects and captures each scene. No downloaded models, textures, fonts, photography, or other external artwork is used.

## Regenerate

Run with a real rendering display, not `--headless`, whose dummy renderer cannot return captured frames. From the repository root, using the pinned Godot executable on PATH:

```bat
godot --path tools\learning_scenes --script res://render_scenes.gd --quit-after 20 -- --kind menu --output "%CD%\operator\src\openxr_operator\ui\static\brand\scenario-menu.webp"
godot --path tools\learning_scenes --script res://render_scenes.gd --quit-after 20 -- --kind place --output "%CD%\operator\src\openxr_operator\ui\static\brand\scenario-place.webp"
godot --path tools\learning_scenes --script res://render_scenes.gd --quit-after 20 -- --kind room --output "%CD%\operator\src\openxr_operator\ui\static\brand\scenario-room.webp"
```

On macOS or Linux, replace `godot` and the Windows paths with the platform equivalents. Then rebuild and check the public export:

```bat
uv run --project operator python tools/build_public_site.py
uv run --project operator python tools/build_public_site.py --check
```

The shared `workspace.js` changes both the image and its scenario-specific alt text when a tab is selected. The three images have identical intrinsic dimensions to prevent layout shifts.
