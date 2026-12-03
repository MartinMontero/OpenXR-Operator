"""Exercise a built public Worker in Chrome and over its real HTTP API.

Run locally with ``uv run --project operator --with playwright python
tools/public_browser_review.py`` or pass ``--base-url`` for a deployed URL.
Playwright is verification tooling only, not an application dependency.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def chrome_path() -> str | None:
    candidates = [
        os.environ.get("CHROME_PATH"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
    ]
    return next((path for path in candidates if path and Path(path).is_file()), None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8787")
    parser.add_argument("--out", default=str(ROOT / "runs" / "public-review"))
    arguments = parser.parse_args()
    base = arguments.base_url.rstrip("/")
    out = Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, object]] = []

    def check(name: str, condition: object, detail: str = "") -> None:
        checks.append({"check": name, "pass": bool(condition), "detail": detail})
        print(
            ("PASS " if condition else "FAIL ")
            + name
            + (f" — {detail}" if detail else ""),
            flush=True,
        )

    with sync_playwright() as playwright:
        request = playwright.request.new_context(base_url=base)
        health = request.get("/api/health")
        health_json = health.json() if health.ok else {}
        check(
            "health endpoint identifies the public Worker",
            health.ok
            and health_json.get("status") == "ok"
            and health_json.get("hosting") == "cloudflare-worker"
            and health_json.get("taskSubmission") is False,
            f"HTTP {health.status}",
        )
        home = request.get("/")
        check(
            "security headers protect the workspace",
            home.ok
            and "default-src 'self'" in home.headers.get("content-security-policy", "")
            and "connect-src 'self' blob:"
            in home.headers.get("content-security-policy", "")
            and "script-src 'self' 'wasm-unsafe-eval'"
            in home.headers.get("content-security-policy", "")
            and home.headers.get("x-frame-options") == "DENY"
            and home.headers.get("x-content-type-options") == "nosniff",
            f"HTTP {home.status}",
        )
        task = request.post("/task", data={"task": "must not execute"})
        check(
            "public task mutation is unavailable",
            task.status == 405 and task.headers.get("allow") == "GET, HEAD",
            f"HTTP {task.status}",
        )
        missing_api = request.get("/api/not-a-route")
        check(
            "unknown API returns JSON 404",
            missing_api.status == 404,
            f"HTTP {missing_api.status}",
        )
        missing_page = request.get("/not-a-workspace-page")
        check(
            "unknown page returns the real 404 page",
            missing_page.status == 404,
            f"HTTP {missing_page.status}",
        )

        favicon = request.get("/assets/brand/magic-lantern.ico")
        favicon_png = request.get("/assets/brand/favicon-32.png")
        check(
            "browser icons use the simplified handcrafted lantern",
            favicon.ok
            and favicon.body()[:4] == b"\0\0\1\0"
            and favicon_png.ok
            and favicon_png.body()[:8] == b"\x89PNG\r\n\x1a\n"
            and 'rel="icon"' in home.text()
            and 'href="data:,"' not in home.text(),
            f"HTTP {favicon.status} / {favicon_png.status}",
        )

        launch_options = {"headless": True, "args": ["--disable-background-networking"]}
        executable = chrome_path()
        if executable:
            launch_options["executable_path"] = executable
        browser = playwright.chromium.launch(**launch_options)
        page = browser.new_page(
            viewport={"width": 1440, "height": 1050}, device_scale_factor=1
        )
        errors: list[str] = []
        same_origin_requests: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "console",
            lambda message: (
                errors.append(message.text) if message.type == "error" else None
            ),
        )
        page.on(
            "request",
            lambda incoming: (
                same_origin_requests.append(incoming.url)
                if incoming.url.startswith(base)
                else None
            ),
        )
        page.goto(f"{base}/#overview", wait_until="networkidle")
        check(
            "public Overview leads with the Magic Lantern identity",
            page.locator("#overview").is_visible()
            and "Give wings to" in page.locator("#overview-title").inner_text()
            and "Six ways to bring your ideas to life."
            in page.locator("#overview").inner_text()
            and page.locator("#story-intro").is_visible()
            and page.locator(".brand-approval-card").is_visible()
            and page.locator("#overview .hero-brand-mark").is_visible()
            and page.locator(".invitation-grid article").count() == 3
            and page.locator(".pillar-list article").count() == 3
            and page.locator(".product-feature-grid article").count() == 6
            and page.locator(".hosting-grid").count() == 0,
        )
        original_hero_cue = page.locator("#hero-demo-cue").inner_text()
        page.locator("[data-hero-next]").click()
        page.locator("[data-hero-approve]").click()
        check(
            "Overview example approval is interactive and honest",
            page.locator("#hero-demo-cue").inner_text() != original_hero_cue
            and "No Godot project or headset was changed"
            in page.locator("#hero-demo-feedback").inner_text(),
        )
        check(
            "public export has no live task controls or status poller",
            page.locator("#task").count() == 0
            and page.locator('form[action="/task"]').count() == 0
            and page.locator('form[action="/approve"]').count() == 0
            and page.locator('script[src*="status.js"]').count() == 0,
        )
        page.evaluate("window.scrollTo({top: 0, left: 0, behavior: 'instant'})")
        page.screenshot(path=str(out / "desktop-overview.png"), full_page=True)

        page.locator("#story-intro").get_by_role(
            "link", name="Read our full story"
        ).click()
        page.locator("#about").wait_for(state="visible")
        about_text = page.locator("#about").inner_text()
        check(
            "About Us opens the complete Magic Lantern story",
            page.url.endswith("#about")
            and "Our Story" in page.title()
            and page.locator('.primary-nav [data-view-link="about"]').get_attribute(
                "aria-current"
            )
            == "page"
            and page.locator("#about-page-title").is_visible()
            and len(about_text.split()) >= 700
            and "2018 Oaxaca Film Festival" in about_text
            and "Alebrije Worlds" in about_text
            and "Tavern Studios" in about_text
            and "roots in a tavern in Oaxaca" not in about_text
            and "two inheritances behind the name" not in about_text
            and "names remain in folders" not in about_text
            and all(
                page.locator(f"#{chapter}").count() == 1
                for chapter in (
                    "about-first-light",
                    "about-wish",
                    "about-principles",
                    "about-parts",
                    "about-records",
                    "about-now",
                )
            )
            and all(
                name in about_text
                for name in (
                    "Stage Studio",
                    "Wonderworks",
                    "Field Guide",
                    "Festival Lab",
                    "Godot",
                    "Blender",
                    "Unity",
                    "Unreal Engine",
                )
            ),
        )
        page.evaluate("window.scrollTo({top: 0, left: 0, behavior: 'instant'})")
        page.screenshot(path=str(out / "desktop-about.png"), full_page=True)
        page.goto(f"{base}/#about-first-light", wait_until="networkidle")
        check(
            "About story chapters support deep links",
            page.locator("#about").is_visible()
            and page.url.endswith("#about-first-light"),
        )

        page.locator('.primary-nav a[data-view-link="operate"]').click()
        page.locator("#operate").wait_for(state="visible")
        page.locator('#stage-viewer[data-ready="true"]').wait_for(timeout=120000)
        check(
            "Stage Studio keeps an honest example run and creative workbench",
            page.locator("#operate").is_visible()
            and page.locator("#product-preview").is_visible()
            and "Example run · not a live session"
            in page.locator("#product-preview").inner_text()
            and page.locator("[data-stage-preset]").count() == 4
            and page.locator("[data-stage-tab]").count() == 3,
        )
        page.locator('[data-stage-preset="smokeship"]').click()
        page.locator('[data-stage-hand="grab"]').click()
        page.locator("[data-stage-capture]").click()
        page.locator("#stage-tab-bts").click()
        check(
            "Stage Studio presets, simulated hands, and Making-Of notes work",
            "Layered Wing Study" in page.locator("#stage-world-name").inner_text()
            and page.locator("#stage-viewer").get_attribute("data-ready") == "true"
            and "squeezed" in page.locator("#stage-hand-status").inner_text()
            and "Making-Of note saved" in page.locator("#stage-diary").inner_text()
            and "no hardware input was sent"
            in page.locator("#stage-diary").inner_text(),
        )
        page.locator("#stage-tab-props").click()
        page.locator('[data-stage-color="#d93870"]').click()
        page.locator("[data-stage-demo-next]").click()
        page.locator("[data-stage-demo-approve]").click()
        check(
            "Stage Studio whole-asset tint and example approval stay local",
            page.locator('[data-stage-color="#d93870"]').get_attribute("aria-pressed")
            == "true"
            and page.locator("#stage-tint-name").inner_text() == "Bougainvillea"
            and "No action ran" in page.locator("#stage-demo-feedback").inner_text(),
        )
        page.locator('[data-stage-preset="orb"]').click()
        check(
            "turntable preset rotates the real 3D asset",
            page.locator("#stage-viewer").get_attribute("auto-rotate") is not None
            and "One guardian. Every angle."
            in page.locator("#stage-caption-title").inner_text(),
        )
        page.locator("[data-stage-light]").click()
        page.locator("[data-stage-shadow]").click()
        check(
            "inspection light and ground shadow controls affect the viewer",
            page.locator("[data-stage-light]").get_attribute("aria-pressed") == "true"
            and page.locator("#stage-viewer").evaluate("el => el.exposure") > 1.2
            and page.locator("#stage-viewer").get_attribute("shadow-intensity") == "0",
        )
        page.locator("[data-stage-reset]").click()
        check(
            "studio reset restores the original material and guardian view",
            page.locator("#stage-tint-name").inner_text() == "Original"
            and page.locator('[data-stage-color="#ffffff"]').get_attribute(
                "aria-pressed"
            )
            == "true"
            and page.locator("#stage-viewer").get_attribute("auto-rotate") is None
            and page.locator("#stage-caption-kicker").inner_text()
            == "01 / GUARDIAN STUDY",
        )
        page.evaluate("window.scrollTo({top: 0, left: 0, behavior: 'instant'})")
        page.wait_for_timeout(3700)
        page.screenshot(path=str(out / "desktop-stage.png"), full_page=True)

        page.locator('.primary-nav a[data-view-link="kit"]').click()
        page.locator("#kit").wait_for(state="visible")
        check(
            "Wonderworks contains the real setup and deployment boundary",
            page.locator("#kit").is_visible()
            and "Your first new world starts with"
            in page.locator("#kit-title").inner_text()
            and "This website is a preview; it cannot open your 3D world or change your files."
            in page.locator("#get-started").inner_text(),
        )
        hero_mark = page.locator("img.hero-brand-mark")
        crests = page.locator("img.card-artwork")
        emblem = page.locator("img.about-lantern-image")
        check(
            "Handcrafted lantern, crest, and emblem replace the placeholder",
            hero_mark.count() == 1
            and hero_mark.evaluate(
                "img => img.complete && img.naturalWidth === 1024 && "
                "img.naturalHeight === 1024 && "
                "img.currentSrc.endsWith('/assets/brand/magic-lantern-mark.webp')"
            )
            and crests.count() == 2
            and crests.evaluate_all(
                "images => images.every(img => img.complete && "
                "img.naturalWidth === 1536 && img.naturalHeight === 1024 && "
                "img.currentSrc.endsWith('/assets/brand/magic-lantern-crest-3-2.webp'))"
            )
            and emblem.count() == 1
            and emblem.evaluate(
                "img => img.complete && img.naturalWidth === 1400 && "
                "img.naturalHeight === 1400 && "
                "img.currentSrc.endsWith('/assets/brand/magic-lantern-emblem.webp')"
            )
            and page.locator("#kit .kit-crest-image").is_visible(),
        )
        artwork = page.locator(".brand-approval-art")
        check(
            "Overview uses the detailed Stage Studio guardian artwork",
            artwork.evaluate(
                "img => img.complete && img.naturalWidth === 1600 && "
                "img.naturalHeight === 500 && "
                "img.currentSrc.endsWith('/assets/brand/stage-guardian.webp')"
            )
            and page.locator(".brand-approval-art").get_attribute("alt") == "",
        )
        check(
            "installation and source links are available",
            page.locator("#kit")
            .get_by_role("link", name="Download for Windows")
            .first.get_attribute("href")
            == "https://github.com/MartinMontero/Magic-Lantern/releases/latest/download/WonderworksSetup.exe"
            and page.get_by_role("link", name="Source", exact=True).is_visible(),
        )
        check(
            "Godot, Blender, Unity, and Unreal Engine choices are visible",
            page.locator("[data-engine]").count() == 4
            and page.locator("#tab-engine-godot").get_attribute("aria-selected")
            == "true"
            and "Ready to try" in page.locator("#tab-engine-godot").inner_text()
            and "Planned next" in page.locator("#tab-engine-blender").inner_text()
            and "Planned for later" in page.locator("#tab-engine-unity").inner_text()
            and "Planned for later" in page.locator("#tab-engine-unreal").inner_text(),
        )
        page.locator("#tab-engine-blender").click()
        blender_visible = page.locator("#panel-engine-blender").is_visible()
        blender_honest = (
            "Blender support is being planned. It is not ready to use yet."
            in page.locator("#panel-engine-blender").inner_text()
        )
        page.locator("#tab-engine-blender").press("ArrowRight")
        check(
            "engine tabs switch honestly with keyboard navigation",
            blender_visible
            and blender_honest
            and page.locator("#panel-engine-godot").is_hidden()
            and page.locator("#panel-engine-unity").is_visible()
            and page.locator("#tab-engine-unity").get_attribute("aria-selected")
            == "true"
            and "Unity support is planned, but it is not ready to use yet."
            in page.locator("#panel-engine-unity").inner_text(),
        )
        page.locator("#tab-engine-unity").press("ArrowRight")
        check(
            "Unreal remains a roadmap-only engine",
            page.locator("#panel-engine-unreal").is_visible()
            and page.locator("#tab-engine-unreal").get_attribute("aria-selected")
            == "true"
            and "Unreal Engine support is planned, but it is not ready to use yet."
            in page.locator("#panel-engine-unreal").inner_text(),
        )
        page.reload(wait_until="networkidle")
        check(
            "roadmap engine choice persists without enabling execution",
            page.locator("#tab-engine-unreal").get_attribute("aria-selected") == "true"
            and page.locator("#panel-engine-unreal").is_visible()
            and page.locator("#task").count() == 0
            and page.locator('form[action="/task"]').count() == 0,
        )
        page.screenshot(path=str(out / "desktop-unreal-roadmap.png"), full_page=True)
        page.locator("#tab-engine-godot").click()
        page.locator("[data-open-tour]").last.click()
        check("quick tour opens on demand", page.locator("#tour-dialog").is_visible())
        page.locator("[data-close-tour]").click()
        page.evaluate("window.scrollTo({top: 0, left: 0, behavior: 'instant'})")
        page.wait_for_timeout(50)
        page.screenshot(path=str(out / "desktop-kit.png"), full_page=True)

        page.locator('.primary-nav a[data-view-link="learn"]').click()
        page.wait_for_timeout(200)
        check(
            "field guide deep link works",
            page.locator("#learn").is_visible() and page.url.endswith("#learn"),
        )
        page.locator("[data-model-step='layer']").click()
        check(
            "local privacy explanation is plain and visible",
            "A private password protects the connection between the two local parts."
            in page.locator("[data-model-panel='layer']").inner_text()
            and "no remote server receives your project or its data"
            in page.locator("[data-model-panel='layer']").inner_text(),
        )
        check(
            "architecture names the editor, project, add-on, app, and loopback",
            page.locator("#mental-model .arch-node").count() == 3
            and page.locator("#mental-model .arch-addon").count() == 1
            and "Godot editor" in page.locator("#mental-model").inner_text()
            and "Running Godot project" in page.locator("#mental-model").inner_text()
            and "127.0.0.1" in page.locator("#mental-model").inner_text()
            and "OpenXR" in page.locator("#mental-model").inner_text()
            and "GODOT XR" not in page.locator("#mental-model").inner_text(),
        )
        page.locator('.chapter-nav a[href="#ar-studio"]').click()
        check(
            "AR studio deep link works",
            page.url.endswith("#ar-studio") and page.locator("#ar-studio").is_visible(),
        )
        ar_copy = page.locator("#ar-studio").inner_text()
        check(
            "AR creator workflow is concrete and honest",
            all(
                text in ar_copy
                for text in (
                    "ar_starter.gd",
                    "get_ar_status",
                    "set_ar_blend_mode",
                    "ALPHA_BLEND",
                    "ADDITIVE",
                    "human approval",
                    "Passthrough is hardware-dependent.",
                    "they do not prove physical passthrough",
                )
            ),
        )
        art = page.locator("#scenario-art")
        scenario_details = {
            "menu": "Comfort mode toggle",
            "place": "12-sample 0.60-second move",
            "room": "object bottom and tabletop height at 1.12 meters",
        }
        scenario_sources: list[str] = []
        for scenario, detail in scenario_details.items():
            page.locator(f'[data-scenario="{scenario}"]').click()
            art.scroll_into_view_if_needed()
            art.evaluate("img => img.decode()")
            source = art.get_attribute("src") or ""
            scenario_sources.append(source)
            check(
                f"{scenario} loads distinct high-definition practical artwork",
                art.evaluate(
                    "img => img.complete && img.naturalWidth === 2400 && img.naturalHeight === 1350"
                )
                and source.endswith(f"/brand/scenario-{scenario}.webp")
                and art.get_attribute("data-scenario-art") == scenario
                and detail in (art.get_attribute("alt") or "")
                and "No device commands are sent" in (art.get_attribute("alt") or ""),
            )
            page.locator(".loop-lab").screenshot(
                path=str(out / f"desktop-interaction-{scenario}.png")
            )
        check(
            "learning scenarios never reuse one generic image",
            len(set(scenario_sources)) == 3
            and page.locator(".controller-body").count() == 0,
        )
        page.locator('[data-scenario="menu"]').click()
        art.evaluate("img => img.decode()")
        page.locator(".loop-lab").screenshot(path=str(out / "desktop-interaction.png"))

        check(
            "guide contains real commands, demo walkthrough, and documentation",
            "git clone https://github.com/MartinMontero/Magic-Lantern.git"
            in page.locator("#guide-clone").text_content()
            and "uv sync --frozen --project operator"
            in page.locator("#guide-sync").text_content()
            and page.locator("#simulator").count() == 1
            and page.locator("#engines").count() == 1
            and page.locator(".sources a").count() >= 8,
        )
        page.locator("[data-capability-filter='observe']").click()
        check(
            "capability explorer remains interactive",
            page.locator("[data-capability]:visible").count() > 0,
        )
        page.evaluate("window.scrollTo({top: 0, left: 0, behavior: 'instant'})")
        page.wait_for_timeout(50)
        page.screenshot(path=str(out / "desktop-guide.png"), full_page=True)
        page.locator("#mental-model").screenshot(
            path=str(out / "desktop-architecture.png")
        )

        page.locator('.primary-nav a[data-view-link="festival"]').click()
        page.locator("#participant-count").fill("25")
        page.locator("#participant-count").dispatch_event("input")
        check(
            "Festival planner computes and persists locally",
            page.locator("#teams-output").inner_text() == "13"
            and page.locator("#facilitators-output").inner_text() == "4"
            and page.locator("#devices-output").inner_text() == "15",
        )
        page.reload(wait_until="networkidle")
        check(
            "planner survives reload",
            page.locator("#participant-count").input_value() == "25",
        )
        page.evaluate("window.scrollTo({top: 0, left: 0, behavior: 'instant'})")
        page.wait_for_timeout(50)
        page.screenshot(path=str(out / "desktop-festival.png"), full_page=True)
        page.locator("[data-theme-toggle]").click()
        check(
            "dark theme applies",
            page.evaluate("document.documentElement.dataset.theme") == "dark",
        )

        page.set_viewport_size({"width": 390, "height": 844})
        for view in ("overview", "about", "operate", "learn", "festival", "kit"):
            page.goto(f"{base}/#{view}", wait_until="networkidle")
            check(
                f"mobile {view} has no page overflow",
                page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),
            )
            if view == "operate":
                page.locator('#stage-viewer[data-ready="true"]').wait_for(
                    timeout=120000
                )
            if view == "learn":
                page.locator("#mental-model").screenshot(
                    path=str(out / "mobile-architecture.png")
                )
                for scenario in scenario_details:
                    page.locator(f'[data-scenario="{scenario}"]').click()
                    mobile_art = page.locator("#scenario-art")
                    mobile_art.scroll_into_view_if_needed()
                    mobile_art.evaluate("img => img.decode()")
                    page.locator(".loop-lab").screenshot(
                        path=str(out / f"mobile-interaction-{scenario}.png")
                    )
                page.locator('[data-scenario="menu"]').click()
                mobile_art.evaluate("img => img.decode()")
                page.locator(".loop-lab").screenshot(
                    path=str(out / "mobile-interaction.png")
                )
                page.locator("#setup .setup-steps details").evaluate_all(
                    "elements => elements.forEach(element => { element.open = true; })"
                )
                check(
                    "mobile setup commands have no page overflow when expanded",
                    page.evaluate(
                        "document.documentElement.scrollWidth <= innerWidth + 1"
                    ),
                )
                page.screenshot(
                    path=str(out / "mobile-guide-setup-expanded.png"), full_page=True
                )
            if view == "kit":
                for engine in ("blender", "unity", "unreal"):
                    page.locator(f"#tab-engine-{engine}").click()
                    check(
                        f"mobile {engine} roadmap has no page overflow",
                        page.locator(f"#panel-engine-{engine}").is_visible()
                        and page.evaluate(
                            "document.documentElement.scrollWidth <= innerWidth + 1"
                        ),
                    )
                page.screenshot(
                    path=str(out / "mobile-unreal-roadmap.png"), full_page=True
                )
                page.locator("#tab-engine-godot").click()
            page.evaluate("window.scrollTo({top: 0, left: 0, behavior: 'instant'})")
            page.wait_for_timeout(50)
            page.screenshot(path=str(out / f"mobile-{view}.png"), full_page=False)
        page.goto(f"{base}/#learn", wait_until="networkidle")
        page.emulate_media(reduced_motion="reduce")
        check(
            "reduced motion remains honored",
            page.locator(".flow-link>svg path").first.evaluate(
                "e=>getComputedStyle(e).animationDuration"
            )
            in ("1e-05s", "0.00001s"),
        )
        page.evaluate("document.documentElement.dataset.theme = 'light'")
        for width, height, label in (
            (1024, 768, "desktop-1024"),
            (390, 844, "mobile"),
        ):
            page.set_viewport_size({"width": width, "height": height})
            page.goto(f"{base}/#kit", wait_until="networkidle")
            card_layout = page.locator(".kit-command-list>div").evaluate_all(
                """cards => cards.map(card => {
                    const frame = card.getBoundingClientRect();
                    const copy = card.querySelector('p');
                    const copyBox = copy.getBoundingClientRect();
                    const actionBox = card.querySelector('.button').getBoundingClientRect();
                    const overlaps = !(
                        copyBox.right <= actionBox.left || actionBox.right <= copyBox.left ||
                        copyBox.bottom <= actionBox.top || actionBox.bottom <= copyBox.top
                    );
                    return {
                        copyContained: copyBox.left >= frame.left - 1 && copyBox.right <= frame.right + 1,
                        actionContained: actionBox.left >= frame.left - 1 && actionBox.right <= frame.right + 1,
                        separate: !overlaps,
                        textUnclipped: copy.scrollWidth <= copy.clientWidth + 1 && copy.scrollHeight <= copy.clientHeight + 1,
                        cardUnclipped: card.scrollWidth <= card.clientWidth + 1,
                    };
                })"""
            )
            check(
                f"{label} launcher cards keep copy and actions separate and unclipped",
                len(card_layout) == 2
                and all(all(result.values()) for result in card_layout),
                json.dumps(card_layout),
            )
            page.locator(".kit-launchers").screenshot(
                path=str(out / f"{label}-launcher-cards.png")
            )
        check(
            "no localhost task, approval, or status traffic",
            not any(
                marker in url
                for url in same_origin_requests
                for marker in ("/status", "/task", "/approve", "token=")
            ),
        )
        check("no browser JavaScript or CSP errors", not errors, "; ".join(errors[:3]))
        browser.close()
        request.dispose()

    failures = [item for item in checks if not item["pass"]]
    (out / "browser-errors.json").write_text(
        json.dumps(errors, indent=2), encoding="utf-8"
    )
    (out / "results.json").write_text(
        json.dumps(
            {"baseUrl": base, "checks": checks, "failures": len(failures)}, indent=2
        ),
        encoding="utf-8",
    )
    print(
        f"PUBLIC_BROWSER_RESULT {'PASS' if not failures else 'FAIL'} checks={len(checks)} failures={len(failures)}"
    )
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
