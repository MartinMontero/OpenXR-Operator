# SHIP — OpenXR Operator MVP status (2026-11-29)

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

Python suite at last run: **133 passed, 1 marked skip** (the marked real-addon placeholder is now executed by the QA roundtrip); ruff (locked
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

## UNTESTED / open before real users

- **XR hardware**: no headset test. Capture is T2/T3 (D-04); T1 is v2 scope.
- **Export-binary debugger cells**: UNTESTED (no export templates on host).
- **WCAG 2.2 AA formal audit**: keyboard/focus/empty/error states built in;
  no formal audit yet.
- **Fresh-clone install on a second machine**, and the D-14 non-developer
  usability pass with a real non-developer.
- **assign_script execution** is deliberately not wired yet (editor bridge
  integration); it raises a named error, never a silent no-op.

## Residual risks

- CPU inference on the measured floor (Ryzen 5 7530U) is single-digit
  tokens/sec; the UI is designed around that (queued approvals, no
  streaming promises), but W4 must record real numbers.
- Token at rest is plaintext (documented; the threat model is browser →
  engine, not local processes).
- Prompt injection is reduced, not eliminated (D-17 delimiting). The schema,
  capability, containment, and approval gates remain the load-bearing
  controls.
