# W2-02-qa-contract-roundtrip — Fake engine ↔ fake agent; W2 exit-gate replay

| Field | Value |
|---|---|
| Wave | W2 (last card chronologically) |
| Owner | oxr-w-qa |
| Writes | `flows/`, `runs/`, `VERIFICATION.md` |
| Depends on | W2-01-addon-server, W2-02-addon-capture, W2-03-addon-inject, W2-01-operator-fsguard, W2-02-operator-driver, W2-01-qa-demo-project |
| Findings | W2 exit gate (PLAN §2); P-5 contract-test mandate |

## Scope (RPI)

Make the W2 exit gate executable end-to-end. Every line below is executed,
with evidence — this card is the wave's proof, not a restatement of it:

1. Unauth command closes connection (replays TC-SEC-001 against the real pair).
2. Wrong protocol version closes with a clear message (TC-SEC-002 replay).
3. 1 MiB+1 frame rejected, close 1009.
4. 51st message in one second closes the peer, close 1008.
5. Non-black capture at declared tier — artifact on disk, `{path, tier,
   sha256}` verified, tier equals the flow's declaration.
6. Bogus tracker raises — named error on the wire, logged by the operator.
7. Traversal rejected AND logged — a `../` artifact path through the runner
   fails with the fsguard error and appears in the log.

Plus the P-5 standing items as they become executable: bad Origin rejected;
unbypassable approval attempted (stub until W4 wires the approval record —
label it as such, do not fake it).

## Method

Fake engine ↔ fake agent round-trip first (no Godot, no model — deterministic
sockets), then the real addon + real driver against the demo project,
model disabled, T3. Two consecutive clean full runs before the wave is called
done (kit §6.1 loop). Results recorded in VERIFICATION.md with per-step
capture tier, injection tier, and settle outcome.

## Done when

All seven exit-gate lines executed with pasted evidence, two consecutive clean
runs recorded in VERIFICATION.md, commit(s) reference
`W2-02-qa-contract-roundtrip`, card moved to `swarm/done/`. W2 cannot be
called done without this card.

## Executed evidence — DONE (2026-11-29)

Real addon server ↔ real production `GodotDriver`, real main/black demo scenes,
Godot 4.7.1, model disabled. Evidence tooling and all raw artifacts are under
`runs/w2-02-qa-contract-roundtrip/`; no frozen contract or production source
was changed by this replay.

Command (run twice, substituting `run1`/`run2`):

```bat
uv run --project operator python runs\w2-02-qa-contract-roundtrip\roundtrip.py runs\w2-02-qa-contract-roundtrip\run1 C:\Users\User\dev\tools\godot\Godot_v4.7.1-stable_win64.exe "C:\Users\User\AppData\Roaming\Godot\app_userdata\OpenXR Operator Demo Project\openxr_operator.token"
```

Run 1 output (17 checks; full verbatim stream in `run1/roundtrip.log`):

```text
PASS Godot harness started {"scene": "main", "pid": 5848}
PASS TC-SEC-001 unauth close {"code": 1008, "reason": "auth required", "replies": 0}
PASS TC-SEC-002 protocol mismatch {"reply": {"error": "protocol mismatch: server speaks protocol 2", "id": 1, "ok": false, "protocol": 2}, "code": 1008, "reason": "protocol mismatch"}
PASS 1 MiB+1 close {"bytes": 1048577, "code": 1009, "reason": "frame too large"}
PASS 51st message close {"sent": 51, "replies": 50, "code": 1008, "reason": "rate limit"}
PASS TC-SEC-004 capability zero wire {"error": "'set_property' not granted by flow capabilities []", "post_auth_requests": 0}
PASS real Driver scene/property roundtrip {"root": "Main", "label": "STATUS: IDLE"}
PASS nonblack T3 artifact verified {"tier": "t3", "sha256": "5f68121971996dc7045eea9ac4efcfab29816c46f3c4738423e166cac590fc29", "bytes": 6503, "width": 1152, "height": 648}
PASS settle SETTLED {"outcome": "settled", "elapsed_ms": 241, "samples": 3, "delta": 0.0}
PASS settle timeout_proceed {"outcome": "timeout_proceed", "elapsed_ms": 132, "samples": 2, "delta": 0.0}
PASS settle timeout_fail {"outcome": "timeout_fail", "elapsed_ms": 115, "samples": 2, "delta": 0.0}
PASS bogus tracker named wire error + Driver raise {"wire_error": "tracker rejected: must be one of left_hand/right_hand, got 'bogus'", "driver_error": "injection bound nothing or was rejected: tracker rejected: must be one of left_hand/right_hand, got 'bogus' (F-012: silent no-op injection is the worst outcome)"}
PASS TC-SEC-003 traversal rejected + logged {"outcome": "aborted", "detail": "path containment: parent traversal: '../oxr-w2-escape-run1.gd'", "audit_verified": true, "outside_created": false}
PASS unbypassable approval rejection {"outcome": "finished", "set_property_frames": 0, "readback": "STATUS: IDLE", "audit_verified": true}
PASS bad Origin rejected {"http_status": 403, "runtime_state": "idle"}
PASS Godot harness started {"scene": "black", "pid": 25220}
PASS TC-SEC-005 real black-frame Driver error {"driver_error": "engine reported a black frame; not an artifact (TC-SEC-005)", "frame": {"black": true, "black_frame": true, "tier": "t3"}, "artifacts_before": 16, "artifacts_after": 16}
ROUNDTRIP PASS checks=17
```

Run 2 independently launched PIDs 24132 (main) and 31604 (black), repeated
all 17 checks, and returned `ROUNDTRIP PASS checks=17`. Its distinct timing
output was `SETTLED 217 ms/3 samples`, `TIMEOUT_PROCEED 98 ms/2`, and
`TIMEOUT_FAIL 116 ms/2`; the same close codes, zero-wire outcomes, T3
artifact SHA-256, tracker/traversal/Origin/approval/black assertions passed.
See `run2/roundtrip.log` and `run2/summary.json` for the complete pasted
record. Operator logs in both runs contain:

```text
driver capability rejection before dispatch: action=set_property path=/root/Main/StatusLabel
injection rejected by engine: tracker rejected: must be one of left_hand/right_hand, got 'bogus'
fsguard rejected path: reason=parent traversal attempted='../oxr-w2-escape-run<N>.gd' ...
approval decision: REJECTED action=set_property title='Change a property in your scene'
```

Fake-engine ↔ fake-agent and full deterministic regression command ran after
each real replay:

```text
uv run --project operator pytest -q
run1: 133 passed, 1 skipped in 8.03s
run2: 133 passed, 1 skipped in 8.11s
```

Logs: `pytest-run1.log`, `pytest-run2.log`. The marked skip is the placeholder
whose real pair this card executes. `VERIFICATION.md` contains the complete
capture-tier, injection-tier, and settle-outcome ledger. Two consecutive clean
full runs are therefore CONFIRMED; no gate was skipped or weakened.
