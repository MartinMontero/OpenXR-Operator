# VERIFICATION.md

Executed evidence only. States: CONFIRMED / INFERRED / BLOCKED / NOT ATTEMPTED / UNTESTED.
Run artifacts live under `runs/` (git-ignored); this file records what ran and where the log is.

## Loop 2026-12-03 — AR creator workflow

- **CONFIRMED:** `addon/magic_lantern/ar_starter.gd` selects `ALPHA_BLEND`, then
  `ADDITIVE`, only from modes reported by an initialized XR interface; it configures the
  viewport/`WorldEnvironment` and returns a named failure when AR is unavailable. The
  demo exposes read-only `get_ar_status` and approval-gated `set_ar_blend_mode` custom
  tools without changing Wire Protocol v4 or its permission model.
- **CONFIRMED:** Godot 4.7.1 gdUnit4 non-render suite **66 tests, 0 errors/failures**
  (`runs/ar-gdunit.log`) and real-render suite **5 tests, 0 errors/failures**
  (`runs/ar-gdunit-render.log`). Canonical/demo AR sources and tests are byte-identical.
- **CONFIRMED:** operator suite **267 passed, 2 skipped**; launcher suite **17 passed**;
  Ruff passed for operator, changed tools, and launcher. `npm run check --prefix cloud`
  passed the fresh public export, Worker types, and production build.
- **CONFIRMED:** local built-Worker Chrome review **55/55**, including AR deep links,
  concrete setup guidance, hardware limits, and existing mobile overflow checks; no
  JavaScript/CSP errors (`runs/ar-public-review/`).
- **CONFIRMED:** `WonderworksSetup.exe` rebuilt and both `--smoke-test` and
  `--gui-smoke-test` passed. The embedded kit contains all five checked AR/demo files;
  report and run artifacts are excluded.
- **NOT ATTEMPTED:** physical AR/VR headset execution, video passthrough, plane detection,
  meshing, occlusion, persistent-anchor behavior, exact headset-compositor capture,
  device-specific export acceptance, comfort, or real-room safety. The implemented helper
  and automated tests are not represented as those proofs.

## Loop 2026-12-01 — Make3D guardian and interactive Stage Studio

- **CONFIRMED:** Kimi 3D Make exported the original Alebrije Guardian as a 6.98 MB GLB
  with 117,707 triangles and three embedded 2048×2048 PBR maps. Local GLB inspection
  confirmed no external buffer or image URIs. Enabling double-sided materials restored
  the paws to match the source Blender previews; geometry and textures were not changed.
- **CONFIRMED:** the public SVG illustration was replaced with a locally hosted,
  interactive `<model-viewer>` study. Camera presets, orbit/zoom, turntable, exposure,
  warmth, high-key light, ground shadow, whole-asset tint, reset, gesture notes, and
  example approval run only in the browser. No geometry is generated or uploaded.
- **CONFIRMED:** focused UI tests **22 passed**; full operator suite **208 passed,
  2 skipped**. Ruff passed for the changed Python files; `npm run check --prefix cloud`
  passed the fresh-export check, Worker types, and production build.
- **CONFIRMED:** real-Chrome/HTTP built-Worker review **35/35** with zero JavaScript/CSP
  errors, no task/status traffic, and no horizontal overflow on all five mobile views.
  Artifacts: `runs/stage3d-final-review/results.json`, desktop/mobile screenshots, and
  `browser-errors.json` (empty).
- **NOT ATTEMPTED:** new headset, external OpenXR/T2 acceptance, real-model inference,
  Blender/Unreal execution, T1, screen-reader, or friend-run usability execution. Those
  acceptance boundaries remain unchanged.

## Loop 2026-11-30 — Magic Lantern rebrand and browser validation

- **CONFIRMED:** the supplied brand guide and prototype were applied as Magic Lantern /
  Stage Studio / Wonderworks, with five views and all prior local/public tools retained.
  See `docs/BRAND-REBRAND.md` for the feature map and compatibility boundaries.
- **CONFIRMED:** focused UI suite **21 passed**; full Python suite **207 passed, 2 skipped**;
  total coverage **90.45%** with `model.py`, `schema.py`, and `fsguard.py` at 100%.
- **CONFIRMED:** Ruff format/lint, strict mypy, vendor scan, Node syntax for source and
  generated scripts, `npm run check --prefix cloud`, Worker types, and production build.
- **CONFIRMED:** real-Chrome local review **23/23** with zero JavaScript errors, including
  task → approval → result. Artifacts: `runs/ux-review/results.json`, screenshots, and
  `browser-errors.json` (empty).
- **CONFIRMED:** real-Chrome/HTTP built-Worker review **32/32** through `cf dev` on Vite
  port 5173, with zero JavaScript/CSP errors, no task/status traffic, and no horizontal
  overflow on all five mobile views. Artifacts: `runs/public-review/results.json`,
  screenshots, and `browser-errors.json` (empty).
- **CONFIRMED:** public Stage Studio uses only local SVG/CSS/JavaScript and browser state.
  It opens no Godot/headset/model/ledger connection and emits no task or approval form.
- **NOT ATTEMPTED:** new headset, real-model, Unity, Blender, Unreal, T1, screen-reader, or
  friend-run usability execution. This rebrand does not change any prior hardware result.

## Loop 2026-11-30 — production assignment, exports, inference

- **CONFIRMED:** production editor assignment, scene save, separate restart, and
  running-script readback using Godot 4.7.1 on a disposable demo copy.
- **CONFIRMED:** actual Windows debug and release exports, unattached: named inactive
  editor errors for rescan/assignment, subsequent property readback, non-black T3 capture.
- **FAIL / OPEN:** actual debug export using `--remote-debug tcp://127.0.0.1:6006` reports
  an active game-side channel but no editor acknowledgment; bounded 30 s outcome-unknown
  error returned. No retry or support claim.
- **CONFIRMED:** Python 206 passed, 2 skipped; gdUnit4 32 non-render and 4 render tests.
- **MEASURED:** three real Ollama requests, all schema/capability-valid; timings and the
  absence of a proven resize speedup are recorded in `docs/PERFORMANCE.md`.
- **NOT ATTEMPTED:** T1, physical headset/runtime, friend-run usability, and second-machine
  fresh-clone validation. No unit or export result is evidence for those boundaries.

## Loop 2026-10-29 — W2-01-qa-demo-project harness bring-up

Scope note: this is the harness bring-up loop, not a full verification loop.
The full loop (clean build, all gates, all flows model-disabled then
model-enabled) is not runnable yet: the addon server (W2-01-addon-server) and
the operator flow runner (W2-02-operator-driver) have not landed. No
model-enabled anything exists to run; nothing here claims otherwise.

Environment: Windows 11, cmd, Godot 4.7.1.stable.official.a13da4feb
(`C:\Users\User\dev\tools\godot\Godot_v4.7.1-stable_win64.exe`),
gdUnit4 v6.2.2 @ 0127a55f.

| # | Check | Command | Result | Evidence |
|---|---|---|---|---|
| 1 | Headless import pass (W0-06) | `godot --headless --path demo_project --import` | PASS, rc=0. Two ERROR lines: `plugin.gd` not found (CONFIRMED gap, escalated — addon skeleton has no plugin.gd; non-fatal) | `runs/w2-01/01-import.log` |
| 2 | Scene load `main.tscn` | `godot --headless --path demo_project res://scenes/main.tscn --quit-after 5` | PASS, rc=0, no errors | `runs/w2-01/02-scene-load.log` |
| 3 | Scene load `black.tscn` (TC-SEC-005 fixture) | `godot --headless --path demo_project res://scenes/black.tscn --quit-after 5` | PASS, rc=0, no errors | `runs/w2-01/03-black-scene-load.log` |
| 4 | gdUnit4 headless dry-run (closes W0-06) | `godot --headless --path demo_project -s addons/gdUnit4/bin/GdUnitCmdTool.gd -a addon/tests -rd <abs>/runs/w2-01/gdunit4-reports --ignoreHeadlessMode` | PASS: 4/4 test cases, 0 errors, 0 failures, 0 orphans, gdUnit4 exit code 0 — **run twice consecutively, green both times**. First attempt without `--ignoreHeadlessMode` refused with abnormal exit 103 (gdUnit4 v6.2.2 headless guard — CONFIRMED, escalated for CI). CONFIRMED: `-rd` is project-relative; absolute path used to keep reports under `runs/` | `runs/w2-01/04-gdunit4-dry-run.log`, `runs/w2-01/gdunit4-reports/report_1/` |
| 5 | `flows/smoke.yaml` structural parse, model-disabled (T3) | `uv run --project operator python runs/w2-01/check_smoke_parse.py` | PASS, rc=0: YAML parses; header keys/tiers valid per `docs/contracts/flow-schema.md`; capabilities `[]` (deny-all) intact; `project: ./demo_project` and `scene: res://scenes/main.tscn` resolve on disk; all 3 steps in command vocabulary | `runs/w2-01/05-smoke-parse.log` |

### flows/smoke.yaml step ledger (per flow-schema contract)

| Step | Command | Capture tier | Inject tier | Settle outcome |
|---|---|---|---|---|
| 0 | `launch {clean: true}` | — | — | NOT RUNNABLE YET — needs addon server + operator driver (W2 planes not landed) |
| 1 | `settle {timeout: 8000}` | — | — | NOT RUNNABLE YET — same. `on_timeout` absent, so the S-15 parse-time validation has nothing to reject |
| 2 | `capture {label: "after-launch"}` | t3 (header) | a3 (header) | NOT RUNNABLE YET — capture plane is W2-02-addon-capture |

Un-runnable steps are named, not skipped silently, per the card.

### Security spot-checks this loop (executed, not read)

- Vendor gate on the new Python side: `uv run --project operator pytest -q` —
  see below; vendor scan itself runs inside that suite (TC-SEC-010).
- gdUnit4 zip hash pinned and recorded (`demo_project/VENDORED.md`); vendored
  tree copied unmodified from the pinned commit.
- Token surface: none yet — no server code exists to generate
  `user://magic_lantern.token`. UNTESTED (addon plane).

### Operator suite regression (addon bring-up must not break W1 gates)

Executed `uv run --project operator pytest -q` after landing the harness:
52/52 passed (log: `runs/w2-01/06-pytest.log`). CONFIRMED.

### Two-consecutive-clean-runs rule

Harness bring-up checks 1–3 and 5 ran once each; check 4 (gdUnit4) ran green
twice consecutively (second run after correcting the report path to absolute).
The wave-level "two consecutive clean full runs" rule applies to full
verification loops, which cannot exist until the server/driver planes land.
First full loop will re-run everything above.

### Coordination note (CONFIRMED, escalated)

Orchestrator commit `8cfc4e2` swept this session's untracked `demo_project/`
tree into a `git add -A`-style commit mid-verification
(`git show 8cfc4e2 --stat`). Content is bit-identical to the verified state;
no rework needed. Flagged in
`swarm/requests/W2-01-qa-register-ci-requests.md` item 4.

## Loop 2026-10-30 (evening) — W4 UI smoke with digest-pinned model (S-09)

| # | Check | Command | Result | Evidence |
|---|---|---|---|---|
| 1 | Model pull | `ollama pull qwen2.5vl:7b` | CONFIRMED: pulled 6.0 GB, present in `ollama list` (ID 5ced39dfa4ba) | `runs/ollama-pull.log` |
| 2 | S-09 digest pin | `GET /api/tags` | CONFIRMED: digest `5ced39dfa4bac325dc183dd1e4febaa1c46b3ea28bce48896c8e69c1e79611cc` (ID matches first 12 chars). Pin form: `qwen2.5vl:7b@sha256:5ced39dfa4bac325dc183dd1e4febaa1c46b3ea28bce48896c8e69c1e79611cc` | `runs/w4-ui/api-tags.json` |
| 3 | Demo engine + harness | `godot --path demo_project --audio-driver Dummy --magic-lantern-harness` (windowed) | CONFIRMED: server bound 127.0.0.1:9099; Python client auth ok, scene_tree returned Main/StatusLabel/World, ping ok | `runs/w4-ui/engine_check.py` output (session log) |
| 4 | UI end-to-end (D-14 path) | `magic-lantern ui --project demo_project --token-file <engine token> --godot <godot exe>` | **CONFIRMED**: token gate 401/401/200, Origin gate 403, task accepted, approval card rendered plain-language (saved HTML: 'Change a property in your scene — Node: /root/Main/StatusLabel — Set text to: STATUS: RED', rationale labelled 'its words, not verified', no raw JSON — one probe heuristic false-fired on CSS class names, resolved by inspection), human approve → engine executed set_property → independent wire readback returned `STATUS: RED`; hash-chained audit records approval (approver=human) + execution + step-2 validation rejections; step-2 model output failed schema twice → aborted (kit §2.8 path working as designed) | `runs/w4-ui/ui3.log`, `drive_ui.py` output, `approval-card.html`, `audit-tail.jsonl` |
| 5 | S-09 digest addressing (executed) | ollama 0.40.7 `/api/chat` probes | CONFIRMED: `model@sha256:<digest>` → 400 invalid model name (chat AND /api/show); `model@<id12>` → 400; **bare digest ID `5ced39dfa4ba` → 200 works** (content-addressed), but adapter `health()` then fails (checks `id:latest` tag) — pin enforcement needs adapter support, escalated. Tonight's run used the tag with the digest verified against `/api/tags` immediately before the run | `runs/w4-ui/ollama_digest_probe.py`, `verify_pin.py` (pin match: True) |
| 6 | Token hygiene | — | temp copy `runs/w4-ui/engine.token` deleted after the run; engine token never logged | — |

S-09 register note: `docs/dependency-register.md` is orchestrator-owned and still
absent; the model digest row is escalated via
`swarm/requests/W2-01-qa-register-ci-requests.md`.

## Loop 2026-11-29 — W2-02-qa-contract-roundtrip / Phase 0 integration truth

Environment: Windows 11, Python 3.13.14, uv 0.11.11, ruff 0.16.2,
Godot 4.7.1.stable.official.a13da4feb. Model disabled; the deterministic
backend identifies itself as `qa-scripted-no-model`. The evidence runner is
`runs/w2-02-qa-contract-roundtrip/roundtrip.py`; its harness loads the real
demo scenes and real addon server/capture/inject modules. The client is the
production `GodotDriver`.

Executed independently for `run1` and `run2`:

```bat
uv run --project operator python runs\w2-02-qa-contract-roundtrip\roundtrip.py runs\w2-02-qa-contract-roundtrip\run<N> C:\Users\User\dev\tools\godot\Godot_v4.7.1-stable_win64.exe "C:\Users\User\AppData\Roaming\Godot\app_userdata\Magic Lantern Demo Project\magic_lantern.token"
```

Both returned `ROUNDTRIP PASS checks=17`. Raw output, Godot/operator logs,
verified audit chains, agent bundles, and summaries are under
`runs/w2-02-qa-contract-roundtrip/run1/` and `run2/`. No token value is logged.

| Gate | Executed result (both runs) |
|---|---|
| TC-SEC-001 | unauth ping: zero replies, close 1008 `auth required` |
| TC-SEC-002 | `protocol mismatch: server speaks protocol 2`, then close 1008 |
| Oversize | 1,048,577 bytes: close 1009 `frame too large` |
| Rate | 51 sent, 50 replies, close 1008 `rate limit` |
| TC-SEC-004 | capability `[]` rejected `set_property`; instrumented post-auth requests=0 |
| Real roundtrip | scene root `Main`; `StatusLabel.text == STATUS: IDLE` |
| Non-black capture | 1152x648 T3 PNG, 6503 bytes, SHA-256 `5f68121971996dc7045eea9ac4efcfab29816c46f3c4738423e166cac590fc29`; on-disk bytes/hash verified |
| Bogus tracker | named wire rejection for `bogus`; real Driver `TrackerBindError`; engine+operator logs present |
| TC-SEC-003 | `../ml-w2-escape-run<N>.gd` aborted pre-approval/write; fsguard logged; audit verified; outside file absent |
| Approval bypass | REJECTED; zero subsequent `set_property` frames; readback stayed `STATUS: IDLE`; audit verified |
| Bad Origin | Flask request gate HTTP 403; runtime stayed idle |
| TC-SEC-005 | real black scene: `{black:true, black_frame:true, tier:t3}`, no path; real Driver error; PNG count 16 before/after |

Per-step raw evidence is in each `roundtrip.log` and `summary.json`.

### Capture/injection/settle ledger

| Step | Capture tier | Injection tier | Settle outcome |
|---|---|---|---|
| Non-black artifact | t3 actual = t3 declared | n/a | n/a |
| Normal settle | t3 per poll | n/a | run1 SETTLED 241 ms/3 samples/delta 0; run2 SETTLED 217 ms/3/delta 0 |
| Timeout boundary, proceed policy | t3 | n/a | run1 TIMEOUT_PROCEED 132 ms/2; run2 98 ms/2 |
| Timeout boundary, fail policy | t3 | n/a | run1 TIMEOUT_FAIL 115 ms/2; run2 116 ms/2 |
| Bogus tracker | n/a | a3 reply, rejected pre-injection | n/a |
| Black frame | t3, no artifact | n/a | n/a |
| Traversal/approval observations | t3 | n/a | not invoked |

Timeout branches used `stable_samples=10, timeout_ms=0` against real captures;
they are branch evidence, not animation-synchronisation claims. The normal
settle is SETTLED, not an all-TIMEOUT_PROCEED run.

### Two consecutive clean runs + CI

- `uv run --project operator pytest -q` after each replay: **133 passed,
  1 skipped in 8.03s** and **133 passed, 1 skipped in 8.11s**
  (`pytest-run1.log`, `pytest-run2.log`). The skip is the marked placeholder
  replaced by this real replay.
- Run1 PIDs 5848/25220 (main/black); run2 PIDs 24132/31604. Both summaries
  have 17/17 PASS and no FAIL.
- Format repair `d4e2dfe`: CI
  https://github.com/MartinMontero/Magic-Lantern/actions/runs/46349832108
  confirmed static/Format green.
- Item 2c + gdUnit4 commit `0ab64c8`: CI
  https://github.com/MartinMontero/Magic-Lantern/actions/runs/46350844116
  green end to end (static, pytest, import, parse, both gdUnit4 suites, Xvfb
  render). Local pre-push: 9/9 parses, 32/32 regular and 4/4 render cases.

## Loop 2026-11-29 — pinned real model-in-loop (S-09, Phase 0)

Prerequisites executed: Ollama client 0.40.16, server PID 30032; `/api/tags`
contained `qwen2.5vl:7b` at exactly
`5ced39dfa4bac325dc183dd1e4febaa1c46b3ea28bce48896c8e69c1e79611cc`
(`runs/phase0-model/api-tags.json`). A fresh headful demo process (PID 27320)
ran `godot --path demo_project --audio-driver Dummy --magic-lantern-harness`; its log
confirmed server+capture+inject+editor_bridge wired. Production-driver auth,
scene root `Main`, and initial readback `STATUS: IDLE` all passed.

The requested UI command ran once (process PID 31576, with an ephemeral UI
token supplied through `MAGIC_LANTERN_UI_TOKEN`):

```bat
uv run --project operator magic-lantern ui --project demo_project --token-file "C:\Users\User\AppData\Roaming\Godot\app_userdata\Magic Lantern Demo Project\magic_lantern.token" --model qwen2.5vl:7b@sha256:5ced39dfa4bac325dc183dd1e4febaa1c46b3ea28bce48896c8e69c1e79611cc
```

Executed HTTP/model driver: `uv run --project operator python runs\phase0-model\drive_ui.py`.
Output:

```text
PASS UI no-token gate HTTP 401
PASS UI wrong-token gate HTTP 401
PASS UI authenticated index HTTP 200
PASS UI bad-Origin gate HTTP 403
PASS in-process exact digest health True
PASS in-process wrong digest fails closed False
PASS one real model task accepted HTTP 302
PASS real model produced approval card {"state": "running", "pending": ["00b07bee3533"], "error": ""}
PASS approval card names requested change
PASS human approval accepted once HTTP 302
PASS independent real-Driver readback STATUS: RED
TERMINAL_OR_NEXT_STATE {"error": "", "pending": [], "state": "done", "summary": "validation failed twice: set_property requires 'path'", "task": "Set the status label text to STATUS: RED"}
PASS UI run reached terminal state
PASS audit hash chain verifies runs/audit.jsonl
PASS audit records approval and execution approval=True executed=True
MODEL_E2E_RESULT PASS failures=0
```

The first real qwen2.5vl action was a valid `set_property` to `STATUS: RED`;
one human approval executed it and a separate engine connection confirmed the
readback. The second model response omitted `path`; schema validation rejected
both the initial response and its one permitted retry, then aborted as
required. No second mutation was approved or executed. This is recorded here
as model-quality evidence, not rewritten as a clean finish.

Evidence: `runs/phase0-model/model-e2e-summary.json`, `approval-card.html`,
`audit-evidence.jsonl`, Godot/Ollama/UI logs, and the timestamped UI artifact
bundle under `runs/`. Current audit records 8–11 are the new approval,
execution, and two validation rejections. The UI process was stopped after
the run; the demo and Ollama were left running for inspection.
