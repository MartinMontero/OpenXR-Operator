# Public Cloudflare Workers deployment

## Production entry points

- **Public workspace:** <https://magic-lantern.these3remain.workers.dev>
- **Health:** <https://magic-lantern.these3remain.workers.dev/api/health>
- **Worker name:** `magic-lantern`
- **Source:** <https://github.com/MartinMontero/Magic-Lantern>

The Worker serves the product overview, expanded About Us story, Godot quickstart, AR/passthrough guide, Field guide, Godot School, Festival Lab,
static assets, and health endpoint. No custom domain or Cloudflare zone is changed by this
deployment.

## Runtime boundary

Cloudflare Workers do not run the Godot editor, the Python agent, or Ollama, and they
cannot connect to a visitor's loopback interface. The production architecture therefore
has two explicitly separate planes:

| Plane | Runs where | Responsibility |
|---|---|---|
| Public web | Cloudflare Worker + Workers Static Assets | Read-only product overview, learning content, simulations, Festival planner, source/install links, health |
| Project control | Each user's own Godot machine or another runtime they operate | Godot addon, Python agent, local/private UI, model, project data, approvals, audit records |

The public site has no task-submission or approval implementation. It does not claim a
hosted Godot session. Users install the operator from the repository to control a real
project.

### Engine availability

The public Operate page exposes keyboard-accessible Engine tabs for Godot, Blender,
Unity, and Unreal Engine. The selected tab is stored only in the visitor's browser.

- **Godot — available now:** shows the existing local installation and project-control flow.
- **Blender — planned next:** presents D-16 and the work required for a real driver.
- **Unity — roadmap:** presents D-19 and the work required for a real driver and bridge.
- **Unreal Engine — roadmap:** presents D-19 and the work required for a real driver.

Blender, Unity, and Unreal are visibility and roadmap choices, not execution backends. No
driver, bridge, installer, or real-engine verification for these engines is present. The local UI
continues to construct `GodotDriver` directly and does not offer an unsupported engine
selector.

Festival plans and checklist state remain in the visitor's browser local storage. The
Worker has no accounts, project database, analytics beacon, or third-party frontend
assets. Standard Cloudflare request/observability processing still applies.

## Worker controls

`cloud/src/index.ts` provides:

- `GET`/`HEAD /api/health`, including an explicit `taskSubmission: false` contract;
- JSON 404 responses for unknown `/api/` routes;
- HTTP 405 with `Allow: GET, HEAD` for mutation methods;
- streamed static-asset responses through the generated `ASSETS` binding;
- CSP, frame denial, MIME sniffing protection, referrer, permissions, and HSTS headers;
- structured error logging without request query strings in observability.

`cloud/cloudflare.config.ts` enables Workers Logs and sampled Traces. The public source
contains no API keys, UI tokens, account IDs, or Godot tokens.

## Repeatable build

Requirements: Python with `uv`, Node.js matching `cloud/package.json`, and the locked
Python/Node dependencies. From the repository root:

```bat
uv sync --frozen --project operator
npm ci --prefix cloud
npm run site:build --prefix cloud
npm run check --prefix cloud
```

`tools/build_public_site.py` renders the shared Jinja templates with `public=True` into
`cloud/public/`. Its safety gate fails if the export contains a task form, approval form,
status poller, tokenized URL, or local-only main state. `npm run site:check --prefix cloud`
fails when committed static output is stale.

The real local Flask UI remains intact. Its token, Origin, loopback, CSP, and approval
contracts are not relaxed for public hosting.

## Browser verification

Start the Worker locally:

```bat
npm run dev --prefix cloud -- --port 8787
```

Then, in another terminal:

```bat
uv run --project operator --with playwright python tools/public_browser_review.py --base-url http://localhost:8787
```

Against production:

```bat
uv run --project operator --with playwright python tools/public_browser_review.py --base-url https://magic-lantern.these3remain.workers.dev
```

The review checks health, headers, read-only mutation behavior, real 404s, public honesty
markers, About Us chapter deep links, AR studio deep links and hardware limits, installation links, all four engine tabs, keyboard navigation, selection persistence
without task execution, navigation, simulations, planner math and persistence, mobile overflow
(including both roadmap panels), reduced motion, local-only request absence, and browser/CSP
errors. The current local result is **55/55 checks passed**, including the complete About Us story, AR studio guidance and hardware limits, handcrafted emblem/crest artwork, browser icons, and distinct 2400 x 1350
artwork and accessible descriptions for all three learning scenarios. Screenshots and results go to the
ignored `runs/public-review/` directory (or the explicit `--out` directory). Playwright is
transient verification tooling, not a runtime dependency.

## Deploy

Authenticate with the official `cf` CLI and select the intended Cloudflare account:

```bat
cf auth whoami
npm run deploy --prefix cloud -- --dry-run
npm run deploy --prefix cloud
```

Do not put Cloudflare credentials in `cloudflare.config.ts`, `.env` files, or Git. The
existing local launcher and the public Worker are deployed independently.

## Current limits

- The public Worker is a distribution, learning, and planning surface—not a remote Godot
  executor or multi-user agent service.
- No custom domain, user accounts, cloud project storage, or public collaboration
  backend is configured.
- A fully hosted project-control plane would require separate Godot-capable compute and
  a new authenticated tenant/approval security design; it is not silently approximated
  by this Worker.
