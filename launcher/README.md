# Wonderworks Setup for Windows

A double-click launcher for people who do not use a terminal, PowerShell, Git, or GitHub.

## For creators

1. Download `WonderworksSetup.exe` from the link on the [Wonderworks Starter Kit](https://openxr-operator.these3remain.workers.dev/#kit).
2. Double-click it. Choose an install folder, or keep the suggested one.
3. Keep **Full setup** selected to install the private AI assistant. Choose **Install Wonderworks**.
4. When setup finishes, choose **Open Wonderworks**. The Godot demo and a private Stage Studio page in your browser will open.

There is no repository ZIP to extract and no account to create. The setup executable already contains the starter kit. It downloads Godot 4.7.1, the locked Python app environment, portable Ollama, and `qwen2.5vl:7b` directly from their official release sources.

### What to expect

- **Windows 10/11, 64-bit x64** is required.
- First-time full setup needs internet and approximately **12 GB of free space**. Ollama and the AI model are large; a slow connection can take a long time.
- Downloads have visible progress. Tool archives are SHA-256 verified. Partial tool downloads resume with HTTP Range, and Ollama retains completed model layers.
- Everything large stays in your chosen folder. Wonderworks does not change PATH, install Git, install system Python, require administrator access, or alter an existing Ollama installation. It uses its own loopback AI port (`11435`).
- The only outside files are a small launcher-location settings file and the optional Desktop shortcut.
- **App-only setup** skips Ollama and the model. Reopen the wizard and choose **Finish AI setup** before using the assistant.
- After the initial downloads, the default local-AI workflow does not need a hosted AI service. Stage Studio still asks before every project mutation.

### If something goes wrong

- **Interrupted download:** reconnect and choose **Retry**. Completed files and model layers are reused.
- **Not enough space:** free space or choose another install folder. Do not choose a folder containing unrelated personal files.
- **Another app is using a port:** close the other Godot demo, local web app, or AI software named in the message, then retry.
- **A step fails:** choose **Open setup logs**. `app-setup.log`, `ollama.log`, `godot.log`, `stage-studio.log`, and `launcher-error.log` contain technical details for a support request.
- **No Desktop shortcut:** open `Wonderworks.exe` in the chosen install folder. Shortcut failure does not undo an otherwise successful installation.
- **Windows warning:** this open-source build is not currently code-signed, so SmartScreen may show an unknown-publisher warning. Download only from the official Magic Lantern release linked above. Release checksums are provided for verification.

Do not share `state/ui-token` or Godot's `openxr_operator.token`; they are private local passwords. Closing the launcher does not close Godot or the local services. Close the Godot window when finished; local services exit when you shut down or restart Windows, or can be ended in Task Manager.

## Build and test (developers)

The launcher itself uses only the Python standard library and Tkinter. End users do not need Python because PyInstaller packages it, Tk, the launcher, and the starter kit into one windowed executable.

From the repository root on 64-bit Windows:

```powershell
uv run --project operator pytest -q launcher/tests
uv run --project operator ruff check launcher/src launcher/build.py launcher/entrypoint.py launcher/tests
uv run --project operator --with-requirements launcher/requirements-build.txt python launcher/build.py
```

The build writes:

- `dist/WonderworksSetup.exe` — standalone, windowed x64 executable;
- `launcher/build/wonderworks-kit.zip` — deterministic embedded source-kit archive (build intermediate).

`build.py` also starts the executable with `--smoke-test`, which opens the actual embedded kit and verifies required runtime files. `--gui-smoke-test` additionally constructs and destroys the Tk window without entering its event loop.

The bundle excludes virtual environments, Godot imports, caches, reports, logs, and run artifacts. It includes the operator lockfile/source, Godot addon, demo with resource UID files, deterministic flow, licenses, and security guide. Pinned tool URLs and hashes live in `launcher/src/wonderworks_launcher/downloads.py`; update all three together and test a clean installation when upgrading a tool.

## Current limits

- Only Windows x64 has the graphical setup wizard. The existing shell/PowerShell scripts remain the manual macOS/Linux path.
- The wizard installs and opens the included demo. Connecting a different Godot project still requires copying/enabling the addon and selecting its token as described in the Field Guide.
- No physical-headset acceptance test is implied by launcher or desktop tests. Those limits remain in `VERIFICATION.md`.
- The executable is not signed and there is no automatic updater. Download a newer release explicitly.
- Automated tests cover configuration, archive traversal/symlink rejection, verified resume, retry/idempotence, bundle contents, and runtime guards. A full multi-gigabyte clean-machine installation still needs a release smoke test on a representative Windows PC.
