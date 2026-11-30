# OpenXR Operator v1.0.0 release notes

**Build XR experiences by describing them. Local-first, vendor-clean, human-approved.**

## What it does

OpenXR Operator observes a running Godot project, asks a configured model for a proposed
change, validates that proposal against a strict action schema and capability set, and
shows a plain-language approval card. A property or code change is sent to Godot only
after the user approves that specific card. Rejections and invalid model output do not
execute. Observations, decisions, executions, and failures are recorded in a
hash-chained audit log and run artifacts.

The release also includes deterministic YAML flows that exercise the same Godot driver
without contacting a model, a token-gated loopback browser UI, T2/T3 capture and
verification, and the executable demo project used by the integration checks.

## Who it is for

- Creators who want to describe a Godot change and inspect every proposed mutation
  before it happens.
- Godot and XR developers who want a local approval loop plus repeatable, model-free
  test flows and evidence bundles.

This is development-side tooling, not an OpenXR runtime or a headset service. It does not
install a global OpenXR layer, require a Meta account, or export a finished game for you.

## Install and start

See `README.md` for prerequisites and the current launch instructions. The demo requires
Godot **4.7.1**, `uv`, and Ollama with the configured vision model. No cloud account is
needed for the default local backend.

## Security and privacy

The addon and browser UI bind to loopback. Engine and UI tokens are separate and are
plaintext at rest; tokenized URLs and run artifacts must be treated as sensitive. Hosted
model egress is explicit opt-in and can send screenshots, scene data, and task text to
the one configured provider. Read `SECURITY.md` before connecting a real project or a
hosted backend.

## Known limits

- **Capture is T2/T3 only. There is no T1 headset-composited capture and no executed XR
  headset test.** Current observation is screen-based.
- **Export-template debugger cells are untested.** Export templates were not installed on
  the build host; editor/debugger behavior was tested only in the configurations listed
  in `SHIP.md` and `VERIFICATION.md`.
- **CPU inference can be slow.** On the measured Ryzen 5 7530U floor, local vision-model
  inference is single-digit tokens/sec. Approval waits are expected; no streaming or
  real-time latency promise is made.
- **Model quality is not guaranteed.** Schema-invalid output is rejected after one retry.
  A syntactically valid but unwanted proposal still requires the user to reject it.
- **`assign_script` execution is not wired into the editor bridge.** It raises a named
  error rather than silently succeeding. Code-writing capability is limited to the paths
  and actions actually exercised in the recorded evidence.
- **Accessibility scope:** the release records its executed keyboard, focus, label, and
  contrast checks. It does not claim a complete WCAG 2.2 AA certification or screen-reader
  audit.
- **Human usability scope:** a simulated checklist is not a non-developer usability pass.
  See `SHIP.md` for the current friend-run status rather than treating simulation as a
  human pass.

`SHIP.md` is the release evidence ledger and the authority for additional untested items.

## Release artifacts

- Source archive generated from the `v1.0.0` Git tag.
- `sbom.cdx.json`, generated from the locked Python environment and committed to the release.
- `SHA256SUMS-v1.0.0.txt` for the published source archive and SBOM.

Verify downloaded files against the checksums and confirm the tag/commit through the
repository. The checksum file provides integrity against accidental corruption or a
mismatched download; it is not a substitute for a signed release.
