# Godot 3D Magic Lantern mark

`render_logo.gd` builds an abstract light aperture from procedural 3D meshes, lights it, and
captures a transparent 1600 × 1200 PNG plus an optimized WebP. Four beveled obsidian arcs,
brass trim, twin orbital rings, and a suspended amber crystal replace the former literal
winged-lantern illustration. No downloaded models, textures, fonts, or other external art
assets are used.

## Regenerate

Use the repository-pinned **Godot 4.7.1** release. Run with a real rendering display
(not `--headless`, whose dummy renderer cannot return the captured frame):

```bat
godot --path tools\godot_logo --script res://render_logo.gd -- --output "%CD%\operator\src\openxr_operator\ui\static\brand\magic-lantern-3d.png"
```

On macOS or Linux:

```sh
godot --path tools/godot_logo --script res://render_logo.gd -- --output "$PWD/operator/src/openxr_operator/ui/static/brand/magic-lantern-3d.png"
```

The script writes `magic-lantern-3d.webp` beside the PNG automatically. Rebuild the
public site afterward:

```bat
uv run --project operator python tools/build_public_site.py
```

The scene uses an orthographic three-quarter camera, custom solid arc and crystal meshes,
physically based metal, and warm/cool studio lighting. The transparent background lets the
same asset work in either site theme.
