# Magic Lantern brand overhaul

## Canonical identity

The user-supplied `brand_overhaul_creative_identity.md` and
`magic_lantern_wonderworks_prototype final.html` consistently use **Magic Lantern**. That
spelling is authoritative; the prompt's “Magic Latern” spelling is not propagated.

- **Magic Lantern** is the single flagship creative studio. Flagship line: **Give wings to
  new worlds.**
- **Stage Studio** is the live workspace inside Magic Lantern. The installed local version
  retains the real Godot task, approval, status, result, and guidance workflow.
- **The Wonderworks Starter Kit** is Magic Lantern's free offline companion pack, not a
  parent or sponsor. Mission line: **Craft courageous realities.**

The public interface has six destinations: Overview, About Us, Stage Studio, Field Guide, Festival
Lab, and Starter Kit. Existing `#operate`, `#learn`, and `#festival` links remain valid.
`#stage`, `#guide`, `#wonderworks`, `#story`, and `#about-us` are friendly aliases. Local mode still opens the
real Stage Studio by default; public mode opens Overview.

## Visual system

The local stylesheet and inline SVG artwork implement the supplied courtyard ivory,
obsidian, brass/hearth, copal, agave, and bougainvillea palette. Headings use a Fraunces-
first local font stack with Georgia/Palatino fallbacks; no font or script CDN is required.
The custom emblem combines a curved rear handle, scalloped chimney, brass body, optical
lens, copal smoke, and folkloric wings. Light/dark themes, reduced motion, semantic colors,
focus indicators, responsive navigation, and existing token-authenticated assets remain.

The prototype's Tailwind, Three.js, Google Fonts, and Phosphor CDN dependencies were not
copied. All artwork, CSS, and JavaScript are served locally under the existing CSP.
The product identity now uses the three user-supplied handcrafted lantern artworks. The
full framed emblem appears in the About hero. The wordmark-free crest preserves its complete
scrollwork, ivy, lantern, and dragon guardians in a **1536 x 1024** card render used by both
First Light and Wonderworks; the caption sits directly below it with no empty banner gap.
The simplified **1024 x 1024** lantern mark replaces the former green-box placeholder in the
Overview lockup and supplies the browser favicon and multi-size Windows application icon.
All artwork is served locally, with no external image or font dependency.

`tools/prepare_crest_assets.py` converts the three supplied source images into optimized WebP,
JPEG/PNG, favicon, and ICO derivatives. The 3:2 conversion extends the obsidian background at
the sides rather than cropping away the crest's corner details. `launcher/build.py` passes the
resulting `magic-lantern.ico` to PyInstaller. The obsolete Godot green-box renderer and its
generated product assets are removed; the Alebrije guardian remains separate Stage Studio
example artwork, never a substitute for this identity.

## Learning scenario renders

The Field Guide has three distinct, locally hosted **2400 x 1350 WebP** scenes, one for each learning tab. Menu check shows the Settings panel, a controller ray on the Comfort toggle, and OFF to ON capture evidence. Place & press shows separate start/end controller poses, a smooth-approach path, primary input on the named spatial button, and pressed-state evidence. Room scan shows labeled room surfaces, a clear boundary, a bounded tabletop placement, and matching contact heights. Selecting a tab updates both the image and its detailed alt text; the loop steps never replace these with generic controller artwork.

The reproducible Godot 4.7.1 source is in `tools/learning_scenes/`: procedural PBR geometry, embedded interfaces, and evidence overlays. It uses no stock photography, downloaded models, external textures, or generated anatomy. The obsolete close-up photograph and its photo-only generator are removed. See `tools/learning_scenes/README.md` for the three render commands.

Edit the shared templates and assets under `operator/src/magic_lantern/ui/`, then run
`uv run --project operator python tools/build_public_site.py`. The script renders the public
template and copies the current CSS and brand files into `cloud/public/`. Its `--check` mode
fails when that generated export is stale; a separate Cloudflare deployment is still needed
to change the hosted site.

## Feature preservation map

- **Overview:** uses the same plain, practical English as Wonderworks across its six current
  Godot capability cards, model choice, four-step workflow, open-source/security links, honest
  limits, and Field Guide callout. Its brand hero, interactive example approval, three-beat
  invitation, three plain-English pillars, and short story introduction lead into About Us.
- **About Us:** develops the full Magic Lantern story across six readable chapters: the historic
  lantern; the documented lineage from the 2018 Oaxaca Film Festival through Alebrije Worlds to
  Tavern Studios; the wish behind the project; its creative and privacy principles; the four parts
  of the experience; the value and limits of creative records; and an honest account of the current
  beta. Oaxaca's place in that history is the film festival, while Tavern Studios' tavern metaphor
  refers to gathering places generally—not to a specific tavern in Oaxaca. Includes chapter deep
  links and a community invitation.
- **Local Stage Studio:** retains the native task form and examples, running states,
  progress stepper, exact-change approval/rejection forms, unverified rationale disclosure,
  result/error/empty states, safety card, operational guidance, status polling, and tour.
- **Public Stage Studio:** retains the labelled example approval run and adds story seeds,
  scene direction, look ranges, a tactile Lantern Glass illustration, prop selection and
  pigment/visibility/scale controls, simulated VR hand actions, Making-Of browser notes,
  and example creator receipts. These are explicitly simulations. No live Godot session,
  headset capture, model request, video export, legal certificate, or ledger is claimed.
- **Field Guide:** retains all Godot basics, the labelled Meta XR Operator reference,
  architecture explorer, interactive loop, eight capability filters, Unity setup and
  platforms, prompt builder, test guidance, limits, and dated sources.
- **Festival Lab:** retains the seven-stage journey, format tabs, capacity heuristics,
  zoning, role details, safety scenarios, production checklist, copy/reset actions, and
  local persistence.
- **Starter Kit:** adds the Wonderworks hierarchy and actual repository component map while
  retaining the Godot/Blender/Unreal tabs, verified launcher commands, quickstart, public
  deployment boundary, and roadmap details.

No backend task, approval, driver, or planner behavior was removed. Product identifiers,
storage keys, and local access-header names now use Magic Lantern consistently.

## Complete Magic Lantern naming

The repository, Python package and imports, `magic-lantern` commands, launcher filenames,
`.magic-lantern` state directory, Godot add-on, token paths, debug helpers, and public
deployment all use Magic Lantern naming. The public story does not ask visitors to understand
or keep track of technical naming changes.

The brand blueprint's Making-Of language is mapped to the captures and time-stamped,
tamper-evident run history that exist today. The UI explicitly says that automatic video
reel export is not implemented and that example receipts are not legal ownership proof.
Local inference remains the default; a supported hosted provider can still be explicitly
configured, so the copy does not claim that network use is impossible in every setup.

## Verification

The focused Flask/UI suite covers both deployment modes, unique IDs, local-only assets,
no inline handlers, exact local task/approval fields, the six views, the public demo's
no-network boundary, keyboard wiring, contrast, responsive navigation, and reduced motion.
The real-Chrome scripts under `tools/ux_browser_review.py` and
`tools/public_browser_review.py` exercise the retained workflows and new interactions.
See `VERIFICATION.md` for the final command results and unchanged hardware limitations.
