# UX/UI redesign — Magic Lantern: direct, learn, gather, and apply

## Product intent

Magic Lantern now has six destinations rather than one undifferentiated form. The former
OpenXR Operator identity is retained only where it explains technical compatibility or the
historical Meta reference boundary.

- **Overview** leads with “Give wings to new worlds,” the community invitation, three
  plain-English pillars, six current Godot capabilities, model choice, the four-step task
  loop, a short brand-story introduction, source/security links, and honest limits. Its example
  approval is interactive but cannot change a project.
- **About Us** develops the complete project story in six chapters, covering the historic
  magic-lantern inspiration, the wish behind the studio, its principles, the four parts of the
  experience, creative records, current limitations, and an invitation to participate.
- **Stage Studio** is the real local Godot workspace, retaining the task form, focused
  approval cards, status, results, and guidance. In the read-only public export it becomes
  a clearly labelled interactive illustration with story seeds, look controls, prop and
  hand simulations, Making-Of browser notes, and example receipts. It opens no socket and
  makes no model or headset request.
- **Field Guide** retains practical Magic Lantern basics, then clearly labels the Meta XR
  Operator architecture, tool explorer, and Unity setup as reference material. Its loop,
  prompt builder, testing guidance, limits, and sources remain intact.
- **Festival Lab** retains the independent Vancouver concept studio, seven-stage journey,
  three formats, capacity heuristics, spatial zoning, roles, safety scenarios, and locally
  persisted production checklist.
- **Wonderworks Starter Kit** is explicitly Magic Lantern's free offline companion pack. It
  maps the real repository components and retains the Godot quickstart, launcher commands,
  deployment boundary, and honest Blender/Unreal roadmap tabs.

The guide deliberately distinguishes Magic Lantern's Godot operator from Meta XR Operator's
Unity/OpenXR API-layer/MCP architecture. The primary product copy uses warm, direct language
without turning proposed features into verified capabilities. Making-Of captures and audit
records are not described as shipped video-reel exports or legal ownership certificates.
See `docs/BRAND-REBRAND.md` for the identity, visual system, and feature-preservation map.

## Source handling

Reviewed on 2026-11-30:

- User-supplied **Magic Lantern master brand blueprint** and **Magic Lantern / Wonderworks
  interactive prototype**. Applied the canonical naming, message hierarchy, palette,
  five-view information architecture, and local emblem/artwork. Replaced CDN dependencies
  with local CSS/SVG/JavaScript and labelled simulated controls rather than importing their
  placeholder direct-connection behavior.
- User-supplied **Meta XR Operator overview** (updated Sep 9, 2026), **Getting started**
  (Oct 27), **Standalone 207.0.1** (Oct 13), **Simulator overview** (Nov 2), Unity OpenXR
  settings (May 11), and Core SDK overview (Dec 12, 2025).
- Nina Castillo's supplied VR.org article. Its v205 prerequisite is historic relative to
  the supplied v207 official docs. Its blanket hand-tracking limitation conflicts with the
  newer official hand/gesture support and is labelled rather than repeated as current fact.
  Its audio, motion, subtle-visual, moving-target, and static-scenario cautions are
  identified as secondary-source QA guidance.
- User-supplied **Design Field Manual — Apple HIG vs Google Material Design**. The 13 pages
  were rendered for visual reading because ordinary PDF text extraction returned only code
  fragments (875 characters). Applied principles: content deference, token-driven surfaces,
  one primary action per view, responsive bottom/rail navigation, semantic HTML, 44–48 px
  targets where practical, WCAG 2.2 AA, reduced motion, system typography, and light/dark
  color schemes.
- All three Google links exported successfully. They contained the official overview, the
  article, and a byte-identical copy of the local design-manual PDF; they were not counted
  as independent corroboration.

Festival formats, staffing/device calculations, zoning, roles, and activities are original
planning proposals—not official Meta guidance, venue facts, safety certification, or a
booked event. The capacity heuristic is two people per pod, one floating facilitator per
four pods (minimum one), and 10% spare devices rounded up. Dedicated access/safety,
welcome, technical, and gallery staffing still require production planning.

## Interaction and accessibility model

- Six-view hash deep links and browser history; `#stage`, `#guide`, `#wonderworks`, `#story`,
  and `#about-us` aliases; all content remains present without JavaScript.
- Native forms, buttons, labels, details/summary, and dialog; no inline handlers or remote
  assets. Existing token, Origin, loopback, CSP, and approval contracts are unchanged.
- Arrow/Home/End keyboard support for engine, platform, and format tab sets.
- User-initiated tour with native focus containment and Escape; no forced first-run modal.
- Explicit light/dark choice persisted locally; OS color preference is the initial default.
- Learning simulations never send device commands. Copy actions have a visible status and
  a manual fallback message. Planner and checklist data stay in local storage and can be
  reset.
- Status polling retains the existing no-focus-change behavior when status is unchanged.
  A newly arrived approval heading receives focus after the status-driven reload.
- Empty, running, error, completion, and pending states use text as well as color. Error
  copy asks the operator to inspect the run log rather than claiming no prior action ran.

## Public Worker mode

The same templates render a token-free public site for Cloudflare Workers. Public Overview
is the brand home; public Stage Studio is a labelled local illustration with no backend;
Wonderworks retains the installation path and engine availability tabs. Field Guide and
Festival Lab retain their interactive tools. The public Worker is read-only
and states plainly that it does not run Godot or accept project changes. It never polls
`/status` or emits task/approval forms. See `docs/CLOUDFLARE.md` for the production boundary,
repeatable export, deployment, and browser review.

## Verification evidence

Focused Flask/UI suite:

```bat
uv run --project operator pytest -q operator/tests/test_ui.py operator/tests/test_ui_accessibility.py operator/tests/test_ui_reconnect.py
```

Result after the Magic Lantern rebrand: **21 passed**. The full project suite and
CI-equivalent Python coverage command also passed: **207 passed, 2 skipped; 90.45% total
coverage**, with `model.py`, `schema.py`, and `fsguard.py` at 100%. Ruff format/lint, strict
mypy, Node syntax checking, and the vendor gate passed. Focused UI checks cover real
task/approval HTTP behavior, token/Origin/CSP gates, decision fields, contextual control
names, unique IDs in both modes, local assets, source boundaries, Godot-only local execution,
all five views, the public demo's no-network boundary, all three public engine tabs, keyboard
wiring, local selection persistence, both themes' semantic color pairs, focus indicators,
target sizing, responsive five-item navigation, and reduced motion.

Real Chrome review (Playwright driving the installed Chrome executable):

```bat
uv run --project operator --with playwright python tools\ux_browser_review.py
```

Result: **23/23 checks passed; zero browser JavaScript errors.** The review exercises the
local Overview controls, privacy dialog, Starter Kit, Stage alias, tour/deep links,
architecture details, scenarios, capability filters, Quest setup, prompt generation,
festival journey/format/planner math, safety feedback, dark mode, mobile overflow, reduced
motion, and a task → approval → result round-trip.
Screenshots and machine-readable results are under the ignored `runs/ux-review/` directory.
Playwright is transient verification tooling, not a project dependency.

The public Worker export passed a separate **32/32-check real-Chrome/HTTP review** against
`cf dev` on the current Vite port: health and security headers, read-only mutations, 404
behavior, no task/status traffic, the brand-first Overview, interactive hero approval,
Stage Studio presets, simulated hands, prop controls, Making-Of notes, and example approval,
the Wonderworks setup boundary, all six current capability cards, all three engine choices,
keyboard switching and selection persistence without execution, navigation, planner math and
persistence, all five mobile layouts including both roadmap panels, reduced motion, and zero
JavaScript/CSP errors.
`npm run check --prefix cloud` covers stale export detection, generated Worker types,
TypeScript, and the production build.

## Boundaries of this pass

- This is a frontend/content redesign. No live headset, Unity, Meta SDK, or real-model run
  was performed for this pass, and no such claim is made.
- Desktop/mobile Chrome interaction and visual checks are not a substitute for a named
  screen-reader study, cross-browser matrix, friend-run D-14 usability test, or venue safety
  review. Those remain separate human validation work.
- The v1.0.0 annotated tag and published release remain historical artifacts at commit
  `841079d`. This later working-tree redesign is not silently represented as part of that
  release, nor are its prior CI results reused as evidence for the new files.
