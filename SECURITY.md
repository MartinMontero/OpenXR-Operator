# Security policy

## Supported version

Security fixes are made on `main` and released from the current v1 release line. The
v1.0.0 release notes and `SHIP.md` distinguish executed checks from untested limits;
neither this policy nor a successful test suite is a guarantee that a system is secure.

## Trust boundaries

### Loopback services

The Godot addon listens only on `127.0.0.1:9099`. The browser UI listens only on
`127.0.0.1:5000`. The browser talks to the operator, not directly to Godot. These are
local-only boundaries, not network authentication for other machines. Do not expose
either port through a proxy, container publish rule, SSH forward, or firewall rule.

Ollama is the default model backend and is contacted at its loopback address. A local
model can still consume substantial CPU, memory, and disk. Keep Godot, Ollama, Python
dependencies, and the operating system updated.

### Tokens and local data

- The Godot addon generates a 64-hex-character engine token and stores it at
  `user://magic_lantern.token`. The operator reads that trusted local file. The token
  is plaintext at rest; on Windows its protection comes from the user-profile ACL.
- The UI requires a separate token on every request. `MAGIC_LANTERN_UI_TOKEN` can provide a
  stable operator-chosen value; otherwise the UI generates a random value. The tokenized
  URL is sensitive because anyone who can use it from the same machine can act as that
  UI user, including approving a pending card.
- Treat terminal scrollback, browser history, launcher state, copied URLs, screenshots,
  and logs as possible token locations. Do not send them publicly. Close the UI and
  choose a new UI token if one is disclosed. Rotate the engine token by stopping the
  demo, replacing its token file with a new 64-hex value, and restarting both sides.
- Run bundles and audit logs can contain screenshots, scene structure, source excerpts,
  paths, and task text. Review them before sharing. Audit hashes reveal tampering; they
  do not encrypt the records.

### Model egress

The default is local-first: project screenshots and scene data go to the configured
loopback model server. There is no automatic fallback to a hosted model.

A hosted backend is an explicit opt-in. Its configuration must allow exactly the one
provider domain that backend declares. Enabling it means screenshots, scene structure,
and task text can leave the machine for that provider; review that provider's retention
and privacy terms before use. The permanent vendor denylist and host checks remain in
force. Loopback binding does not make a hosted model local, and an allowlist entry does
not make provider handling confidential.

### Human approval and untrusted model output

Every mutating agent action requires an approval decision. Read the target, property or
file, and requested value on each card; the model's rationale is quoted untrusted text,
not a verified explanation. Schema validation, capabilities, path containment, and
approval reduce risk but do not eliminate prompt injection or mistakes. Reject any card
you do not understand. There is no auto-approve mode.

The optional OpenXR native layer is deferred and must never install or activate
system-wide implicitly.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting form:

<https://github.com/MartinMontero/Magic-Lantern/security/advisories/new>

Do not open a public issue for an exploitable vulnerability, a live token, or private
project data. Include the affected release or commit, the trust boundary and impact, a
minimal reproduction, and relevant logs with tokens and personal data removed. If private
reporting is unavailable, contact the repository owner through their GitHub profile and
request a private channel rather than posting details publicly.

Please test only against your own checkout and demo project. Do not access another
user's Godot instance, browser UI, model server, files, or tokens.
