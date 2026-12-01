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

The public interface has five destinations: Overview, Stage Studio, Field Guide, Festival
Lab, and Starter Kit. Existing `#operate`, `#learn`, and `#festival` links remain valid.
`#stage`, `#guide`, and `#wonderworks` are friendly aliases. Local mode still opens the
real Stage Studio by default; public mode opens Overview.

## Visual system

The local stylesheet and inline SVG artwork implement the supplied courtyard ivory,
obsidian, brass/hearth, copal, agave, and bougainvillea palette. Headings use a Fraunces-
first local font stack with Georgia/Palatino fallbacks; no font or script CDN is required.
The custom emblem combines a curved rear handle, scalloped chimney, brass body, optical
lens, copal smoke, and folkloric wings. Light/dark themes, reduced motion, semantic colors,
focus indicators, responsive navigation, and existing token-authenticated assets remain.

The prototype's Tailwind, Three.js, Google Fonts, and Phosphor CDN dependencies were not
copied. All artwork, CSS, and JavaScript are served locally under the existing CSP. The
Stage Studio illustration uses original inline SVG and small local interaction scripts;
it does not need a third-party 3D runtime.

## Feature preservation map

- **Overview:** retains the six current Godot capability cards, model choice, four-step
  workflow, open-source/security links, honest limits, and Field Guide callout. Adds the
  brand hero, interactive example approval, three-beat invitation, three plain-English
  pillars, manifesto, and custom emblem.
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

No backend endpoint, token field, approval decision field, driver contract, planner
formula, or local-storage compatibility key was removed.

## Compatibility and honest boundaries

The repository URL, package/import names, `openxr-operator` command, launcher filenames,
`.openxr-operator` state directory, and Godot demo user-data/token path intentionally remain
unchanged. The Godot plugin's visible name and launcher/CLI banners use Magic Lantern.
Changing persisted paths or deployment names would break existing installations without
improving the brand experience.

The brand blueprint's Making-Of language is mapped to the captures and time-stamped,
tamper-evident run history that exist today. The UI explicitly says that automatic video
reel export is not implemented and that example receipts are not legal ownership proof.
Local inference remains the default; a supported hosted provider can still be explicitly
configured, so the copy does not claim that network use is impossible in every setup.

## Verification

The focused Flask/UI suite covers both deployment modes, unique IDs, local-only assets,
no inline handlers, exact local task/approval fields, the five views, the public demo's
no-network boundary, keyboard wiring, contrast, responsive navigation, and reduced motion.
The real-Chrome scripts under `tools/ux_browser_review.py` and
`tools/public_browser_review.py` exercise the retained workflows and new interactions.
See `VERIFICATION.md` for the final command results and unchanged hardware limitations.
