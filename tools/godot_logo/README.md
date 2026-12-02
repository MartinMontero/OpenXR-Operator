# Godot 3D Magic Lantern mark

`render_logo.gd` and `lantern_mesh.gd` build Magic Lantern’s optical instrument from procedural 3D meshes: one rounded agave-enamel housing, an aged-brass lens assembly, warm amber optical glass, and a single dark-metal handle. The result follows `ART_DIRECTION.md`: restrained materials, honest volume, and no orbital decoration or caption. No downloaded models, textures, fonts, or other external art assets are used.

The renderer writes a transparent **1600 × 1600 PNG** and an optimized WebP beside it. The same asset is the visible product mark on Overview and Wonderworks Starter Kit. The alebrije guardian is separate Stage Studio example artwork, never a substitute for this identity.

## Regenerate

Use the repository-pinned **Godot 4.7.1** release. Run with a real rendering display, not `--headless`, whose dummy renderer cannot return the captured frame:

```bat
godot --path tools\godot_logo --script res://render_logo.gd -- --output "%CD%\operator\src\openxr_operator\ui\static\brand\magic-lantern-3d.png"
```

On macOS or Linux:

```sh
godot --path tools/godot_logo --script res://render_logo.gd -- --output "$PWD/operator/src/openxr_operator/ui/static/brand/magic-lantern-3d.png"
```

Rebuild the public site afterward so the generated export receives both images:

```bat
uv run --project operator python tools/build_public_site.py
uv run --project operator python tools/build_public_site.py --check
```

The scene uses an orthographic three-quarter camera, custom rounded housing geometry, physically based enamel and metal, and warm/cool studio lighting. The transparent background lets the same asset work in either site theme.
