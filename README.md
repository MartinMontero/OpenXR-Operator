# Magic Lantern

**Give wings to new worlds.**

Magic Lantern is a warm, local-first 3D, AR, and VR storytelling studio for Godot. Its **Stage Studio** watches your running application, understands what's in it, and acts on your direction — moving controllers, navigating menus, writing and fixing code — while you stay in charge. You describe what you want in plain language. It proposes every change in plain language. Nothing happens until you approve it (D-14). Read-only observation and spatial math stay approval-free; every mutation requires a human decision.

**The Wonderworks Starter Kit** is Magic Lantern's free offline companion pack: the Godot bridge, local agent, demo scene, and private vision-model setup. Wonderworks is part of Magic Lantern, not a separate sponsor or parent brand.

Magic Lantern is the new product identity for **Magic Lantern**. Repository paths, Python imports, CLI commands, and other technical identifiers retain `magic_lantern` / `magic-lantern` for backwards compatibility.

This is an open-source, vendor-clean alternative to Facebook's XR Operator, built for the Godot engine. No coding required to use it. No cloud service required to run it. No data leaves your machine unless you explicitly configure it to.

## Why this exists

Facebook's XR Operator demonstrated that an AI agent can meaningfully help build and test XR experiences. But it's locked to Facebook's hardware, Facebook's AI services, and Facebook's ecosystem. Magic Lantern takes the same core idea — an agent that sees your XR app and acts on your instructions — and builds it open, private, and independent:

- **Open source.** The in-engine plugin is MIT-licensed (use it however you want). The agent is AGPL-3.0-or-later (modifications must stay open).
- **Privacy-first.** The AI runs on your own machine by default. Your project's screenshots and scene data never leave your computer unless you explicitly opt in to a hosted AI provider — and even then, it connects to exactly one provider you choose, never silently (D-12).
- **No vendor lock-in.** Facebook, OpenAI, and xAI are permanently blocked at the code level — not by policy, by architecture (D-11). The system is built for the open ecosystem, not to feed another platform's moat.
- **Godot-native today, multi-engine by roadmap.** Godot 4.7+ is the implemented runtime. Blender (D-16), Unity, and Unreal Engine (D-19) are approved roadmap items, but their drivers and real-engine verification have not shipped.

## Who this is for

- **Creators (no code):** Tell it what to build or fix. It sees your running app, proposes each action in plain English, and executes only what you approve — step by step.
- **XR developers:** The same approval loop, plus a declarative flow runner for repeatable, version-controlled test sessions you can script in YAML and run without any AI model involved.

## How it works

The system has two main pieces that talk to each other through a secure local-only connection:

**The Godot addon** (runs inside your project). A small plugin that instruments your running app — it can see the scene tree (the hierarchy of every object in your project), capture what's on screen, and carry out approved actions like moving objects, injecting scripts, or restarting scenes. It only accepts connections from your own machine (localhost / 127.0.0.1), and every connection requires a security token before anything else happens — not even an error message goes back without it.

**The local agent** (runs alongside your project). A Python program on your computer that connects to the addon, observes what's happening in your app, and decides what to do based on your instructions. It sends the AI model a screenshot and the scene structure, gets back a proposed action, validates that action against a strict schema, and presents it to you in plain language for approval. Read-only queries execute and audit without a prompt; no mutation executes without your yes.

The AI model runs locally by default using Ollama (D-12). It does not contact any cloud service unless you manually configure a hosted provider — and it will never silently fall back to a cloud service if the local model is slow or unavailable (D-13). Every model, local or hosted, connects through the same standardized interface called the ModelBackend contract (D-10), so you can swap models without changing anything else in the system.

### The approval loop (D-14)

When the agent wants to do something that changes your project — set a property, inject a script, restart a scene — it generates a plain-language card describing what it intends to do and why. That card appears in the web interface. You read it and click approve or reject. If you reject it, the rejection is logged and the agent moves on. If you approve, the action executes and the result is recorded. There is no auto-approve mode. Every mutation requires an explicit human decision.

### Deterministic flows (no AI involved)

You can also write flows in YAML that script a sequence of actions — useful for repeatable test runs. These execute against the same addon and driver but skip the AI model entirely. The flow runner validates the YAML at parse time, executes each step, records timing (measured to within ±50 ms), and produces a results bundle with a JUnit report you can check into version control. Hand-writing these files is never required; the system can generate them.

**Canonical design document:** `docs/BUILD_KIT_v3.pdf` (Kimi Code Swarm Edition).
**Build coordination:** see `swarm/STATUS.md` and `docs/prompts/`.

## Current status

v1.0.0 packages the executed MVP integration: authenticated Godot addon and real Driver
roundtrip, schema/capability checks, human-approved mutations, hash-chained audit logs,
deterministic flows, a pinned real-model property change, and the loopback browser UI.
The Python suite and coverage thresholds, Godot suites, browser keyboard checks, secrets
scan, and vulnerability scans are listed with their exact commands in `SHIP.md`.

Known boundaries still include T2/T3 host capture only (no T1 exact headset-compositor capture), no
executed physical-headset acceptance test, slow local CPU inference, and a pending friend-run D-14 usability
pass. The current working tree upgrades the authenticated channel to Wire Protocol v4 and implements all
eight Godot-native XR capability groups: session state, enriched scene/UI inspection, head/controller poses,
tracker input, articulated hands and gaze, corrected non-XR mirror capture, deterministic spatial queries,
and validated custom app tools. A loopback/stdio MCP bridge exposes the same capability, human-approval,
and audit gates as Stage Studio. The optional ADB MR capture path is explicit and disabled by default.
The production editor plugin and approved `assign_script` path remain available (opt in through
`--capabilities`; saving the edited scene and restarting the running scene are disclosed separately). Real unattached Windows
debug/release exports now pass named-unavailable, readback, and T3 capture checks. A
`--remote-debug` export still fails its editor round trip with a bounded no-ack error.
See `SHIP.md`, `VERIFICATION.md`, `SECURITY.md`, `docs/PERFORMANCE.md`, and the historical
`docs/RELEASE-v1.0.0.md` for evidence and limits rather than treating unit coverage as a
headset or usability guarantee. See `docs/UX-REDESIGN.md` for the workspace journey and
`docs/BRAND-REBRAND.md` for the Magic Lantern identity and feature-preservation map.

## Public Magic Lantern studio

Visit **<https://magic-lantern.these3remain.workers.dev>** for the branded Overview, expanded About Us story, interactive Stage Studio example, current capabilities, Field Guide, Festival Lab, and Wonderworks Starter Kit. The public site is read-only: it does **not** run Godot, host Ollama, or accept project mutations. Stage Studio's public controls orbit, light, and tint a pre-generated Kimi 3D Make guardian GLB hosted with the site; they do not generate geometry or open a socket, headset, AI-model, or ledger connection.

The Starter Kit contains the real Godot quickstart and Engine tabs, which distinguish the available Godot installer from the Blender, Unity, and Unreal Engine roadmaps; selecting a roadmap engine does not enable a driver. To control a real project, install Magic Lantern on the machine running your Godot project. That private Stage Studio retains the loopback, token, Origin, and human-approval security contracts. Festival planner state and demo notes stay in the visitor's browser. See `docs/CLOUDFLARE.md` for the architecture, deployment, health endpoint, and verification commands.


## Easiest setup: Wonderworks for Windows

**No terminal, PowerShell, Git, GitHub account, system Python, or administrator access required.**

1. Download **[WonderworksSetup.exe](https://github.com/MartinMontero/Magic-Lantern/releases/latest/download/WonderworksSetup.exe)** on a 64-bit Windows 10/11 computer.
2. Double-click the download, choose an install folder, and keep **Full setup** selected for the private AI assistant.
3. Choose **Open Wonderworks**. The wizard starts the included Godot demo and opens Stage Studio in your browser.

The wizard already contains the starter kit—there is no repository ZIP to extract. It downloads official Godot, Python/app dependencies, portable Ollama, and the private vision model directly, verifies tool checksums, and shows progress. The first setup needs internet and approximately **12 GB of free space**; the model and tools are large. Interrupted downloads can resume, and later launches reuse the installation.

The app-only option skips Ollama and the model, but you must return to the wizard and finish AI setup before using the AI assistant. After the initial downloads, the default local-AI workflow does not require a hosted AI service. See [`launcher/README.md`](launcher/README.md) for the user guide, troubleshooting, build instructions, and limitations. macOS and Linux users can follow the manual instructions below.

## Getting started (manual local project control, no cloud required)

Everything runs on your machine. No account to create, no service to sign up for.

### What manual setup requires

- **Godot 4.7.1** — the open-source game engine ([godotengine.org](https://godotengine.org)). This is where your XR project lives.
- **Python 3.11 or newer** — the language the agent runs on. Most systems have it; check with `python --version` in a terminal.
- **uv** — a fast Python package manager ([docs.astral.sh/uv](https://docs.astral.sh/uv)). Used to install the agent's dependencies with exact, locked versions.
- **Ollama** — a local AI model runner ([ollama.com](https://ollama.com)). This runs the AI on your machine instead of in the cloud. You'll need to pull the default model: `ollama pull qwen2.5vl:7b` (a 7-billion-parameter vision-language model, roughly 4–5 GB download).

### First five minutes (demo, no code)

Install Godot **4.7.1**, `uv`, and Ollama from the links below. Then, from the downloaded
project folder, run one command.

**Windows:**
```bat
powershell -ExecutionPolicy Bypass -File tools\start-magic-lantern.ps1
```
If Godot is not on PATH, add `-GodotPath "C:\path\to\Godot.exe"`.

**macOS / Linux:**
```sh
sh tools/start-magic-lantern.sh
```
Set `MAGIC_LANTERN_GODOT` to the Godot executable if it is not on PATH. The launcher checks the
exact versions, installs only the locked project dependencies, starts missing local
services, and prints and opens a private browser URL. Its files stay under the project;
the first model download can be several gigabytes. To keep the same browser token across
restarts, set `MAGIC_LANTERN_UI_TOKEN` to your own private value (at least 16 characters).

1. Leave the small Godot demo window running. In the browser, type **Set the status label
   text to STATUS: RED** and click **Start task**.
2. Wait for **Needs your approval**. Read the card's target, property or file, and value.
   The model's “why” is its unverified explanation, not a guarantee.
3. Click **Approve** only if that exact change is acceptable. Click **Reject** to block it.
   There is no auto-approve mode. An approval card is a request for one mutation—not
   permission for later cards—and every decision is written to the audit log.
4. Watch the demo label change. If the model cannot produce a valid action after one
   retry, the UI reports the failure instead of executing something else.

The launcher is idempotent: running it again reuses the healthy UI and prints the same
URL when `MAGIC_LANTERN_UI_TOKEN` is unchanged. Read `SECURITY.md` before using a real project
or a hosted model.

### Step by step (manual setup)

**Step 1 — Install the addon into your Godot project.**
Copy the folder `addon/magic_lantern/` into your project's `addons/` directory (so the path looks like `<your-project>/addons/magic_lantern/`). Open your project in Godot, go to Project → Project Settings → Plugins, and enable "Magic Lantern." Run your project once — the addon writes a security token file to your Godot user data directory at `user://magic_lantern.token`. You'll need the path to this file in step 4.

**Step 2 — Install the agent's dependencies.**
In a terminal, from the repo root:
```
uv sync --frozen --project operator
```
This installs everything the Python agent needs, locked to exact tested versions.

**Step 3 — Start Ollama.**
Make sure Ollama is running (it usually starts automatically after installation). If you haven't pulled the default model yet:
```
ollama pull qwen2.5vl:7b
```

**Step 4 — Launch the agent.**
```
uv run --project operator magic-lantern ui \
  --project <your-project> \
  --token-file <path-to-engine-token> \
  [--godot <godot-binary>]
```
Replace `<your-project>` with the path to your Godot project folder and `<path-to-engine-token>` with the path to the token file from step 1. Add `--godot <godot-binary>` if the Godot executable isn't on your system PATH.

**Step 5 — Open the web interface.**
The terminal prints a URL like `http://127.0.0.1:5000/?token=...` — open it in your browser. This is where you describe what you want and approve or reject each action card. The interface runs entirely locally; it never contacts any external server.

### Build augmented reality experiences with Godot

Magic Lantern can help create **AR passthrough experiences as well as 3D and VR scenes**. The reusable [`addon/magic_lantern/ar_starter.gd`](addon/magic_lantern/ar_starter.gd) helper follows [Godot's official AR / Passthrough guide](https://docs.godotengine.org/en/stable/tutorials/xr/ar_passthrough.html): it prefers `ALPHA_BLEND`, falls back to `ADDITIVE` for see-through devices, configures the viewport and `WorldEnvironment`, and returns an explicit error when the initialized XR runtime supports neither AR blend mode.

To use the helper in a Godot project:

1. Configure the project's normal `XROrigin3D`, `XRCamera3D`, OpenXR interface, and target-device export settings.
2. Add a `WorldEnvironment` with an `Environment` resource. Attach `addons/magic_lantern/ar_starter.gd` to a sibling `Node` and set its `environment_path` to the `WorldEnvironment`.
3. Call `switch_to_ar()` or `switch_to_vr()` from an approved project script. Inspect `get_ar_status()` for the runtime's supported modes, current mode, viewport state, and the last error instead of assuming that a headset supports passthrough.
4. Add your virtual objects and interactions, then use Magic Lantern's scene inspection, spatial queries, anchor discovery, controller/hand input, and captures to iterate. Keep the normal human approval for every mutation.

The included demo wires this helper into two validated custom tools:

- **`get_ar_status`** is read-only and reports AR support without changing the scene.
- **`set_ar_blend_mode`** accepts `ar` or `vr`; it requires the `custom_tools` capability and a separate human approval. MCP clients see these as `xr_custom_get_ar_status` and `xr_custom_set_ar_blend_mode`.

Try asking the local Stage Studio to **inspect AR support**, then—on an initialized, compatible runtime—ask it to **switch to AR** and review the approval. To expose the same narrow tools in your own project, follow `demo_project/demo_tools.gd`; the reusable helper does not silently install a new remote command into every project.

**AR limits:** automated Godot tests cover blend-mode selection, viewport/environment configuration, custom-tool validation, and failure without an initialized XR runtime. They are not physical passthrough acceptance tests. Video-passthrough devices may require Godot's OpenXR vendors plugin and platform-specific export settings. Plane detection, meshing, occlusion, persistent anchors, exact headset capture, comfort, and real-room safety remain device/runtime work and must not be inferred from this starter.

### Wire Protocol v4 and MCP

The Godot addon and Python driver use **Wire Protocol v4**. The local agent can inspect
XR/session state, enriched 3D scenes and spatial UI, perform deterministic spatial math,
read hands, discover app tools, and capture verified frames without approval prompts.
Pose, input, gaze, property, code, restart, and mutating custom-tool actions require an
explicit capability and a separate human approval for each action.

An MCP-compatible client can use the same authenticated Godot connection over stdio:

```
uv run --project operator magic-lantern-mcp \
  --token-file <path-to-engine-token> \
  --capabilities set_pose,move_smooth,press,input_vector2,pulse_button,hand_gesture,set_hand_joints,set_gaze,custom_tools
```

The MCP engine socket remains loopback-only and token-first. Omit capabilities that the
client must not use. A mutating call also requires a human approval through MCP
elicitation; clients without elicitation support fail closed and no mutation is sent.
Read-only calls execute and audit without elicitation. Every MCP tool call, approval,
result, and error is appended to `runs/mcp-audit.jsonl` (override with `--audit-log`).
Add `--allow-adb` only when the alpha-blend MR capture fallback is intended; the client
must separately request it on `xr_capture_view`.

A Godot node joins `magic_lantern_tools` and implements
`get_magic_lantern_tools()` plus `call_magic_lantern_tool(name, args)` to expose app-specific
MCP tools. Descriptors carry a name, description, object JSON Schema, and `mutating` flag.
A missing flag is treated as mutating. The demo's `get_stage_summary` and `get_ar_status` are read-only;
`reset_demo_stage` and `set_ar_blend_mode` require `custom_tools` and approval.

### Running a scripted flow (no AI model contacted)

```
uv run --project operator magic-lantern run flows/smoke.yaml \
  --token-file <path-to-engine-token>
```
This runs a scripted test flow against your project without involving any AI model — useful for repeatable, deterministic testing.

## Project structure

| Path | Licence | What it does |
|---|---|---|
| `addon/` | MIT | The in-engine Godot plugin (GDScript). Runs inside your project and gives the agent eyes and hands — scene access, screen capture, and action execution. |
| `layer/` | MIT | An optional OpenXR API layer (C++17/CMake). Only activates when explicitly enabled for a specific application — never system-wide, never automatically. Currently deferred to v2 (D-04). |
| `operator/` | AGPL-3.0-or-later | The Python agent, flow runner, and web UI. The brain that observes, plans, proposes, and — with your approval — acts. |
| `docs/contracts/` | — | Versioned contracts defining how the pieces talk to each other: wire protocol, Driver interface, action schema, flow schema, and ModelBackend. Protocol upgrades land on both ends with compatibility and security tests. |
| `flows/` | — | Declarative test flows — scripted sequences of actions saved as YAML files. These are saved artifacts; hand-writing them is never required. |
| `tools/` | — | Automated enforcement scripts: vendor scanning, documentation-vs-code drift checking, and action-pinning verification. The machinery behind the gates described below. |
| `swarm/` | — | Build coordination: task cards, requests, decisions, and status tracking for the AI agents that built this project. The swarm builds the product; it is not part of the shipped product. |

## Automated safety checks (Gates)

Every change to the codebase must pass all of the automated checks listed below before it can be merged. Every one is blocking — if any single check fails, the change is rejected. Together, they enforce the project's security, licensing, vendor-independence, and quality commitments without relying on anyone remembering to check manually.

| Gate | What it checks |
|---|---|
| **Vendor gate** | Scans all code and dependency lock files to confirm nothing from Facebook, OpenAI, or xAI is present — packages, imports, API endpoints. If someone adds an `openai` package, this fails immediately. |
| **Licence gate** | Verifies every component carries the correct open-source licence (MIT for the addon and layer, AGPL for the agent). |
| **Bind gate** | Confirms the system only listens on `127.0.0.1` (your machine only), never on `0.0.0.0` (all network interfaces, which would expose it to other devices on your network). |
| **Implicit-layer gate** | Ensures the optional OpenXR layer cannot activate itself silently — it must be explicitly enabled per application, per environment. |
| **Secrets scan** | Searches the entire Git commit history for accidentally committed passwords, API keys, or tokens (using gitleaks, a checksummed binary). |
| **SBOM + vulnerability scan** | Generates a complete inventory of every dependency (a Software Bill of Materials) and checks each one against databases of known security vulnerabilities (using osv-scanner). |
| **Format / lint / types** | Enforces consistent code style (ruff), catches common programming errors, and verifies type correctness across the Python codebase (mypy --strict). |
| **GDScript parse** | Validates that all the Godot addon code is syntactically correct and passes lint (gdformat + gdlint). |
| **pytest** | Runs the full Python test suite covering security boundaries, legacy and v4 driver behaviour, approvals, MCP, audit logging, filesystem guards, UI, and more. |
| **gdUnit4** | Runs the Godot-side test suites covering the server, rendering pipeline, script injection, and editor bridge. |
| **Flow smoke test** | Runs a test flow end to end with the AI model disabled, proving the entire pipeline — YAML parsing, driver communication, action execution, result bundling — works independently of any AI model. |

## Security model (non-negotiable)

These are architectural commitments, not configuration options. They cannot be turned off.

**Your data stays on your machine.**
The system only accepts connections from localhost — no device on your network can reach it. By default, it makes zero outbound connections. If you configure a hosted AI provider, it opens exactly one outbound connection to that provider's domain. The trade-off is explicit and documented: every hosted provider you enable is a path by which a screenshot of your project and its scene tree leave the machine (D-12).

**No connection to Facebook, OpenAI, or xAI. Ever.**
These vendors' endpoints are on a permanent deny list applied after all other network resolution and cannot be overridden by configuration (D-11). Azure OpenAI and api.llama.com endpoints are also denied.

**Authentication before everything.**
The engine port requires a security token on the very first message of every connection. Nothing happens before that token is verified — not even an error message confirming what commands exist. One attempt, two-second deadline, connection closed on failure.

**The browser never touches the engine.**
The web interface talks to the agent. The agent talks to the engine. The browser has no direct connection to your running Godot project — a compromised browser tab cannot reach the engine.

**AI output is treated as untrusted data.**
Everything the AI model produces is schema-validated, checked against an allowlist of permitted actions, and presented to you as a plain-language card describing what it wants to do. If it passes validation and you approve, it executes. If it fails validation, it gets one retry, then the attempt is aborted. The model cannot bypass the schema, the allowlist, or your approval (D-14). Model observation content is explicitly delimited as untrusted in the rendering pipeline (D-17).

**Tamper-evident audit log.**
Every action — proposed, approved, rejected, executed — is recorded in a hash-chained log. Each entry's hash incorporates the previous entry's hash, forming a chain. If anyone edits, deletes, or reorders entries, the chain breaks and the tampering is detectable. The log includes a head anchor for truncation detection and automatically redacts secrets.

**OpenXR layer is explicit and scoped.**
The optional OpenXR API layer (deferred to v2, D-04) only activates when explicitly enabled for a specific application in a specific environment. It never installs system-wide and never activates on its own. No implicit manifest.
