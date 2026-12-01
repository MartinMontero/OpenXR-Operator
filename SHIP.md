# SHIP — Magic Lantern (formerly OpenXR Operator) v1.0.0 status (2026-11-29)

## Stage Studio Make3D upgrade — 2026-12-01

This is a public presentation upgrade, not a retroactive v1.0.0 release change. Stage
Studio now renders an original Kimi 3D Make guardian from a locally hosted 6.98 MB GLB
with 117,707 triangles and embedded 2K PBR maps. Its controls are explicitly browser-only
camera, light, material-tint, note, and approval examples; the private Godot workflow is
unchanged.

- Operator: **208 passed, 2 skipped**. Focused UI: **22/22**. Public Worker real
  Chrome/HTTP: **35/35**, including desktop/mobile rendering and zero JavaScript/CSP
  errors. Cloudflare fresh-export, TypeScript, and production-build checks passed.
- No new headset, external OpenXR/T2 acceptance, real-model inference, Blender/Unreal,
  or T1 execution was performed. Those boundaries remain exactly as recorded below.

## Magic Lantern rebrand validation — 2026-11-30

This is a frontend/content identity update, not a retroactive v1.0.0 release change. The
shared local/public UI now includes Overview, Stage Studio, Field Guide, Festival Lab, and
the Wonderworks Starter Kit. Existing backend, approval, guide, planner, and checklist
behavior remains; the public Stage Studio is explicitly a browser-only illustration.

- Python: **207 passed, 2 skipped; 90.45% total coverage**. Model, schema, and filesystem
  gates remain 100%.
- Focused UI: **21/21**. Local real Chrome: **23/23**, including a task → approval → result
  round trip. Public Worker real Chrome/HTTP: **32/32**, with all five mobile layouts, no
  public task/status traffic, and zero JavaScript/CSP errors.
- Ruff format/lint, strict mypy, vendor scan, source and generated JavaScript syntax,
  public-export freshness, Worker TypeScript, and `cf build` passed.
- No new headset, real-model, Unity, Blender, Unreal, or T1 execution was performed for this
  rebrand. Those boundaries remain exactly as recorded below.

## Post-v1.0.0 local closure update — 2026-11-30

The v1.0.0 material below is historical. This section describes the current working tree,
not a retroactively changed release or a new published tag.

- Production `plugin.gd`/`debugger_plugin.gd` now exist. The server autoload assembles
  capture, A3 injection, and the editor bridge; the demo no longer maintains separate
  production wiring. Wire protocol v3 adds `assign_script` and both ends changed together.
- Assignment validates project containment and `.gd` type before approval, has a second
  driver capability check, uses unique operation IDs, ignores stale acknowledgments, and
  treats timeout as outcome-unknown. The approval card discloses edited-scene save and
  separate restart. Engine failure produces an audited `execution_failed` abort.
- **Real editor integration PASS:** in a disposable demo copy, a new Label script was
  assigned to `/root/Main/StatusLabel`, the edited scene was saved, a separate restart was
  requested, and running-game readback returned `production-editor-roundtrip`.
- **Real exports:** Godot 4.7.1 stable and matching installed Windows templates built
  debug and release executables. Both unattached binaries passed named editor-unavailable
  errors, property readback, and verified non-black T3 capture. A debug export attached
  with `--remote-debug tcp://127.0.0.1:6006` still **FAILS** its editor round trip after
  the bounded 30 s no-ack timeout. See `addon/openxr_operator/DEBUGGER.md`.
- **Executed inference benchmark:** cold full-image request 96.339 s (19.200 s load);
  first downscaled request 98.516 s; identical repeated downscaled request 12.203 s.
  All three returned valid property actions. Resize did not reduce Ollama's reported 1,394
  prompt tokens, so no resize speedup or closed CPU boundary is claimed. Provider timing
  and token usage are now retained and audited; full-resolution artifacts are preserved.
  See `docs/PERFORMANCE.md`.
- Local suites after the changes: Python **206 passed, 2 skipped**; gdUnit4 non-render
  **32/32** and real windowed render **4/4**. Ruff, strict mypy, gdlint, and format checks
  are run separately in the final gate. Required model/schema/filesystem files remain at
  100% coverage. Local real-Chrome reviews passed 19/19 local and 25/25 built-Worker
  checks; Worker typecheck/build, npm audit, vendor/action-pin gates, both OSV scans, and
  full-history gitleaks (73 commits) passed. A real model/release task achieved RED with
  readback and audit timing but repeated the mutation and ended at max_steps, not finish.
  Hardware, T1, friend-run D-14, fresh-clone, and complete accessibility boundaries remain open.

## What is built and executed-tested

| Component | Evidence |
|---|---|
| Wire protocol v2, Driver, action schema, flow schema, ModelBackend (frozen contracts) | In repo; all consumers use them |
| Addon: token-first auth, limits, capture (T2/T3), A3 injection, editor bridge | gdUnit4 suites green on the build host (20/20 server, 4/4 render, 29/29 inject, 32/32 bridge) |
| `godot_driver.py` | Real addon ↔ real Driver roundtrip passed twice (17/17 checks each), plus fake-engine auth, id, capability, tier/hash/black and TrackerBindError tests |
| `settle.py` | Timeout measured ±50 ms both modes (TC-SEC-007) |
| `selectors.py` / `flow.py` | Attribute+structural selectors; parse-time validation incl. S-15; deny-all preflight |
| `runner.py` / `artifacts.py` / `cli.py` | Full-stack executed run: YAML→runner→driver→engine→bundle+JUnit, CLI pass and failure paths |
| `approval.py` (D-14) | Plain-language cards for every mutating action; no auto-approve; rejections recorded |
| `auditlog.py` (S-08) | Hash chain; edit/delete/reorder detected; head anchor for truncation; secret redaction |
| `agent.py` | Approved mutation executes; rejection and capability violation never reach the wire; traversal blocked pre-approval; one-retry-then-abort |
| Web UI (M6) | Token required on every request; Origin allowlist on POST; CSP no third-party origins; D-14 cards in browser; approve executes / reject blocks, verified over real HTTP |
| `fsguard.py` | Absolute/.. /symlink/oversize all raise and log (TC-SEC-003) |

Python suite at the final Phase 2 Windows run: **206 passed, 2 marked skips** (the marked real-addon placeholder is now executed by the QA roundtrip); ruff (locked
0.16.2) clean; mypy --strict clean; vendor gate clean; full-history gitleaks
clean.

## Phase 0 integration evidence (2026-11-29)

- **CI Format repaired:** commit `d4e2dfe`; CI run
  [46349832108](https://github.com/MartinMontero/OpenXR-Operator/actions/runs/46349832108)
  confirmed static green. Locked ruff 0.16.2 reproduced and fixed two UI test
  signatures; gdformat 4.5.0 left 9 files unchanged.
- **Real Godot CI green:** commit `0ab64c8` landed item 2c and both gdUnit4
  suites in one workflow commit. CI run
  [46350844116](https://github.com/MartinMontero/OpenXR-Operator/actions/runs/46350844116)
  passed static, pytest, project import, all-addon parse, gdUnit4 and Xvfb +
  Dummy-audio render. Local pre-push: 9/9 parses, 32/32 regular and 4/4 render.
- **Contract roundtrip closed:** commit `fcadeae`; card
  `swarm/done/W2-02-qa-contract-roundtrip.md`. Two real runs each passed 17/17
  checks plus 133 Python tests. Auth/protocol/size/rate closes, zero-wire
  capability rejection, verified T3 artifact, bogus tracker, traversal+logging,
  approval/Origin rejection, black-frame error, and all settle outcomes have
  raw evidence under `runs/w2-02-qa-contract-roundtrip/`. Card CI:
  [46352870889](https://github.com/MartinMontero/OpenXR-Operator/actions/runs/46352870889),
  green.
- **Pinned real model-in-loop:** the exact strong-pin command ran once with
  Ollama and a headful real demo. `/api/tags` matched the required digest;
  correct-pin health passed and a wrong pin failed closed in-process. One
  human-approved `set_property` executed; independent Driver readback returned
  `STATUS: RED`; audit verification passed. The second model step omitted
  `path` twice and was rejected/aborted by the schema guard (no second
  mutation), retained as model-quality evidence. See `runs/phase0-model/` and
  `VERIFICATION.md`.

## Phase 2 hardening evidence (2026-11-29)

### 1. Coverage gate

Executed from the repository root:

```bat
uv run --project operator pytest -q --cov=openxr_operator --cov-report=term-missing --cov-report=json:coverage.json --cov-fail-under=80
uv run --project operator python tools/check_coverage.py coverage.json
```

Final Windows result: **206 passed, 2 skipped in 11.85s; TOTAL 90.41%** (1,335
statements, 128 missing). `model.py`, `schema.py`, and `fsguard.py` each printed
`100.00% (minimum 100%)`. One skip is the real-addon placeholder covered by the real
roundtrip; the other is the POSIX-shell syntax test on Windows. The CI test job uses
the same coverage command plus `tools/check_coverage.py`; `--cov-fail-under=80`
enforces the total and the JSON check enforces each required file at 100%. The new
tests exercise behavior and rejection boundaries; no coverage pragma or exclusion was
added.

### 2. Secrets hard fail (P3-11)

The workflow's actual missing-digest branch was extracted and executed by
`runs/phase2/test-secrets-gate.sh` with Git Bash:

```text
::error::tools/gitleaks.sha256 missing; secrets gate cannot verify its scanner (P3-11)
exit=1
PASS missing digest hard-fails; repository digest is present
```

The digest file remains present. GitHub CI run 46365142464 executed the full-history
present branch successfully; no warning-only fallback remains.

### 3. OSV-Scanner and SBOM

`osv-scanner --version` reported **2.4.0** (`b56b5191…`). The first lockfile scan found
46 vulnerability groups in certifi 2026.7.22, Pillow 12.3.0, setuptools 84.0.0, and
Werkzeug 3.1.8. They were remediated, not ignored:

```bat
uv lock --project operator --upgrade-package certifi --upgrade-package pillow --upgrade-package setuptools --upgrade-package werkzeug
```

Result: certifi **2026.11.20**, Pillow **13.0.0**, setuptools **84.2.1**, Werkzeug
**3.1.9**. `uv sync --frozen --project operator` succeeded and all Python/Godot gates
were rerun. The SBOM command was:

```bat
uv run --project operator cyclonedx-py environment -o sbom.cdx.json
```

The committed CycloneDX 1.6 SBOM names openxr-operator 1.0.0 and has 73 components.
Final scans (JSON evidence under `runs/phase2/`):

```bat
osv-scanner scan source --lockfile operator/uv.lock --config osv-scanner.toml --format json --output-file runs/phase2/osv-lock-after.json
osv-scanner scan source --lockfile sbom.cdx.json --config osv-scanner.toml --format json --output-file runs/phase2/osv-sbom-lockfile.json
```

Both exited **0**; both JSON reports contain **0 sources with findings / 0 vulnerability
groups**. `osv-scanner.toml` has no ignored vulnerabilities or packages and therefore no
accepted risks or expiry dates. CI downloads OSV-Scanner 2.4.0 and verifies the pinned
Linux SHA-256 from `tools/osv-scanner.sha256` before running both scans. The scanner
requires the `.cdx.json` suffix; the initial `sbom.json` name was rejected and corrected
rather than bypassed.

### 4. Keyboard-only browser pass

Executed in Chrome 152 via CDP with `uv run --project operator python
runs/phase2/wcag_browser.py`. Final result: **WCAG_BROWSER_RESULT PASS checks=21
failures=0**. Tab and Shift+Tab order, textarea label, disabled Start-button skipping,
Approve/Reject contextual names, Enter task submission/approval, Space rejection,
3px visible focus, and the accessibility-tree Result heading passed. Measured contrast
examples: task text/background **14.68:1**, Start **16.12:1**, Approve **6.53:1**, Reject
**9.11:1**, focus indicator/background **6.70:1**. Focus stayed on Reject across a real
3-second status poll, and the browser console had no errors.

The initial runs failed and led to fixes: inline polling JavaScript violated the existing
CSP; favicon lookup received a 401; JSON key-order differences caused repeated reloads
and focus loss. The script is now a token-authenticated same-origin static asset, an
empty data favicon avoids the unauthenticated request, and semantic status fingerprints
prevent reload loops. CSP and token gates were not relaxed. Evidence:
`runs/phase2/wcag-browser-results.json` and `wcag-final.png`. This is a scoped keyboard,
focus, label, and contrast check—not a full WCAG 2.2 AA certification. Screen readers,
forced-colors mode, and a complete zoom/reflow audit remain **UNTESTED**.

### 5. D-14 launcher simulation and human status

The launcher was exercised with Godot 4.7.1, Ollama 0.40.16, a fixed test UI token, and
this explicit model pin (the test token itself is intentionally not committed):

```bat
set OPENXROP_MODEL=qwen2.5vl:7b@sha256:5ced39dfa4bac325dc183dd1e4febaa1c46b3ea28bce48896c8e69c1e79611cc
powershell -NoProfile -ExecutionPolicy Bypass -File tools\start-openxr-operator.ps1 -GodotPath "C:\Users\User\dev\tools\godot\Godot_v4.7.1-stable_win64.exe" -NoBrowser
```

Output included `Reusing the running Godot demo.` and the tokenized
`http://127.0.0.1:5000/?token=...` URL. A second invocation printed `Reusing the running
operator UI; no duplicate processes started.`; only one Godot process remained. Syntax
checks passed for both scripts. POSIX end-to-end execution is **UNTESTED**. Initial launcher
checks used `-NoBrowser`; a later default Windows invocation returned success after its
browser-open call, but the resulting browser tab was not independently inspected.

`uv run --project operator python runs/phase2/d14_simulation.py` then drove real HTTP
approval cards. Idle-timeout failures observed before the final run were fixed by
re-authenticating at task start and again **after approval, before mutation**; idle-time
limits were not weakened and uncertain commands are never replayed. Final evidence in
`d14-simulation-final.log`:

- Property task: card approved once (302); independent real-Driver readback was
  **STATUS: GREEN**. A later model step omitted `path` twice and was schema-aborted.
- Code task: card approved once and `generated/status_note.gd` was created with the
  requested GDScript, but without the requested final newline. The exact-byte check
  therefore remains **FAIL**, not rewritten as a clean pass. Seven follow-up mutation
  cards were explicitly rejected; the run ended at its step budget.
- Audit hash chain verified. The generated demo file was removed after evidence capture.

**HUMAN TEST: PENDING.** No friend participated. This was an automated simulation of the
property/code checklist, not a non-developer usability pass and not a fresh-clone test.
The default launcher model is `qwen2.5vl:7b` (a mutable tag); the digest-enforced form
was verified only through explicit `OPENXROP_MODEL`. Exact CPU tokens/sec was not
remeasured in this phase.

## Release preparation evidence

Package metadata is **1.0.0**. `SECURITY.md` documents loopback boundaries, plaintext
token handling, tokenized-URL sensitivity, hosted-provider egress, approval limits, and
private vulnerability reporting. `docs/RELEASE-v1.0.0.md` and `CHANGELOG.md` state the
T2/T3-only capture boundary, missing T1/headset and export-template evidence, CPU
latency, and human-usability status. `sbom.cdx.json` is committed. Source zip and
`SHA256SUMS-v1.0.0.txt` are release artifacts built from the final tag, not files claimed
to have been published before the release step.

Floorplan uses haydenschmitty/floorplan commit
`94f81b463b7617e06d873ac71323ce71644c8399` (v0.11.0), with unattended scan/build logs
under `runs/phase2/`. The scan covered the staged release source: 119 mapped files,
47 links, 4 routes, and 8.4% unassigned. Its medium endpoint-auth heuristic is dismissed
only because `ui/app.py` applies token auth centrally to every route and Origin checks
to POST; the map is not represented as a security audit. The final build completed **119/119 files, 4/4 routes, 14/14 modules**, with
`HEALTH nothing found` and nine recent-work cards. `docs/floorplan/index.html` is the
sanitized artifact export (2,231,711 bytes; generated trailing whitespace normalized), not the machine-specific graph.json; a
search found no local user path. Seven non-fatal warnings remain for the deferred/empty
layer and Ollama nodes, plain-language label suggestions, and optional kit grouping.



## Remote CI evidence

Commit `c84df5641c9e462a782d31f5cd182de610bf4c5f` passed GitHub CI run
[46365142464](https://github.com/MartinMontero/OpenXR-Operator/actions/runs/46365142464).
The static job passed format, lint, strict types, vendor/digest/bind/layer gates,
full-history gitleaks, SBOM generation, and both OSV scans. The test job passed import,
9-file GDScript parse, both gdUnit4 suites, and Xvfb + Dummy-audio render. Its coverage
step printed **206 passed, 2 skipped in 8.61s; TOTAL 90.41%**, with all three required
files at 100%. The two Node.js-20 deprecation annotations were reviewed: GitHub forced
the already-pinned checkout/setup-uv actions onto Node 24; they are warnings, not ignored
test or security failures.

## UNTESTED / open before real users

- **XR hardware**: no headset test. Capture is T2/T3 (D-04); T1 is v2 scope.
- **Export-binary debugger cells**: UNTESTED (no export templates on host).
- **Complete WCAG 2.2 AA audit**: the 21 keyboard/focus/label/contrast checks passed;
  screen readers, forced colors, and complete zoom/reflow remain untested.
- **Fresh-clone install on a second machine**, POSIX launcher end-to-end execution,
  and the D-14 friend-run usability pass. The automated D-14
  simulation and its exact-newline failure are recorded above; the human test is pending.
- **assign_script execution** is deliberately not wired yet (editor bridge
  integration); it raises a named error, never a silent no-op.

## Residual risks

- CPU inference on the measured floor (Ryzen 5 7530U) is single-digit
  tokens/sec; the UI is designed around that (queued approvals, no
  streaming promises); exact latency was not remeasured in Phase 2.
- Token at rest is plaintext (documented; the threat model is browser →
  engine, not local processes).
- Prompt injection is reduced, not eliminated (D-17 delimiting). The schema,
  capability, containment, and approval gates remain the load-bearing
  controls.
