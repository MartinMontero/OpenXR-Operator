# Changelog

## Unreleased — Wire Protocol v4

### Added
- Native Godot XR session, enriched scene/SubViewport UI, spatial math, and dynamic
  custom-tool observation across the authenticated v4 channel.
- XRServer synthetic head/controller trackers, velocity-aware smooth motion,
  boolean/float/Vector2 input, timed pulses, articulated hands, gaze, and control release.
- Lazy non-XR T2 mirror capture, Python PNG variance verification, and an explicitly
  opt-in ADB alpha-blend MR capture fallback.
- Descriptor-aware custom app tools in the demo, with fail-closed `custom_tools`
  capability checks and plain-language approval for mutations.
- Reusable Godot AR/VR passthrough starter with runtime blend-mode inspection, fail-closed
  `ALPHA_BLEND`/`ADDITIVE` setup, and approved demo custom tools for AR/VR switching.
- Stdio MCP JSON-RPC bridge with typed built-in and dynamic tools, human elicitation,
  and hash-chained audit records for every invocation.

### Changed
- Replaced the green-box identity placeholder with the supplied handcrafted lantern emblem,
  wordmark-free First Light/Wonderworks crest, and simplified favicon/Windows app icon.
- Replaced the public competitor architecture, simulator, download, and setup guide with
  Magic Lantern-only Godot architecture, quickstart, security, and verification guidance.
- Added regression coverage rejecting banned-vendor onboarding in local and public UI renders.

### Preserved limits
- `layer/` and T1 exact headset-compositor capture remain separate D-04/W6 scope.
- Physical OpenXR headset, AR passthrough, and vendor-specific room-entity behavior still require
  runtime acceptance; passing desktop/headless tests are not represented as that proof.

## v1.0.0 — 2026-11-29

### Added
- Local-first Godot agent loop with schema-validated model proposals, explicit
  per-action human approval, and hash-chained audit records.
- Authenticated Godot addon, real Driver roundtrip evidence, T2/T3 capture
  verification, deterministic YAML flows, and loopback token-gated browser UI.
- Executable demo project and a pinned real-model property-change proof.
- Release security policy, CycloneDX SBOM, source archive, and SHA-256 checksums.
- Current source-generated Floorplan architecture map.

### Hardened
- CI runs the Python suite with coverage thresholds, including complete line coverage
  requirements for the model, action-schema, and filesystem-containment modules.
- The secrets job fails when its pinned gitleaks checksum is missing.
- OSV-Scanner checks both `operator/uv.lock` and the release SBOM.
- Browser keyboard order, visible focus, labels, and color contrast received an
  executed accessibility pass.

### Known limits
- T2/T3 screen capture only; no T1 headset capture or executed headset test.
- Export-template debugger cells remain untested.
- Local CPU vision inference is slow on the measured hardware.
- The friend-run D-14 usability result is recorded separately in `SHIP.md`; a simulated
  checklist is not represented as a human pass.

See `docs/RELEASE-v1.0.0.md`, `SECURITY.md`, `SHIP.md`, and `VERIFICATION.md` for the
release scope, evidence, residual risks, and untested boundaries.

## Pre-release — v3.0 build (swarm)
- W1: repository scaffold, split licences, frozen contracts, CI gates,
  swarm coordination files. (Build kit v3.0, 9 Aug 2026.)
- Supersedes design kit v2.0 (8 Aug 2026), which superseded v1.0
  (failed audit: RCE chain, broken observation path, vendor-gate violations).
